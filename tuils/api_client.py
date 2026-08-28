"""Scratch API client for fetching project lists, details, and search results."""

from __future__ import annotations

import json
import logging
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Union

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from urllib.parse import quote


JsonResponse = Union[Dict[str, Any], List[Dict[str, Any]]]

if TYPE_CHECKING:
    from config import Config


class ScratchAPIClient:
    """Client for communicating with the official Scratch API."""

    VALID_MODES = {"all", "trending", "popular", "recent"}
    DEFAULT_LANGUAGE = "en"
    MAX_LIMIT = 40
    FEATURED_PROJECT_CATEGORIES = [
        "community_featured_projects",
        "community_most_remixed_projects",
        "community_most_loved_projects",
        "community_newest_projects",
        "scratch_design_studio",
    ]
    FEATURED_STUDIO_CATEGORY = "community_featured_studios"

    def __init__(
        self,
        base_url: str = "https://api.scratch.mit.edu",
        timeout: int = 60,
        connect_timeout: int = 10,
        max_retries: int = 5,
        backoff_factor: float = 2.0,
    ) -> None:
        """Initialize the Scratch API client.

        Args:
            base_url: Scratch API base URL.
            timeout: Read timeout in seconds.
            connect_timeout: Connection establishment timeout in seconds.
            max_retries: Maximum retry attempts for transient failures.
            backoff_factor: Exponential backoff factor between retries.
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.connect_timeout = connect_timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.session = requests.Session()
        self.logger = logging.getLogger(__name__)

        retry_strategy = Retry(
            total=max_retries,
            connect=max_retries,
            read=max_retries,
            status=max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
            backoff_factor=backoff_factor,
            raise_on_status=False,
            respect_retry_after_header=True,
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=10,
            pool_maxsize=20,
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.headers.update(
            {
                "User-Agent": "ScratchDownloader/1.0 (Educational Purpose)",
                "Connection": "keep-alive",
                "Accept": "application/json",
                "Accept-Encoding": "gzip, deflate",
            }
        )

    @classmethod
    def from_config(cls, config: "Config") -> "ScratchAPIClient":
        """Create a Scratch API client from a downloader Config object.

        Args:
            config: Configuration containing API URL, timeout, and retry settings.

        Returns:
            Configured ScratchAPIClient instance.
        """
        return cls(
            base_url=config.api_base_url,
            timeout=config.request_timeout,
            connect_timeout=getattr(config, "connect_timeout", 10),
            max_retries=config.max_retries,
            backoff_factor=getattr(config, "backoff_factor", 2.0),
        )

    def get_projects(
        self,
        mode: str = "all",
        limit: int = 20,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Fetch Scratch projects from the explore endpoint.

        Args:
            mode: Explore mode: all, trending, popular, or recent.
            limit: Number of projects to request, clamped to 1-40.
            offset: Result offset for pagination.

        Returns:
            A list of project dictionaries.

        Raises:
            ValueError: If mode or offset is invalid.
            requests.RequestException: If the network request fails.
        """
        if mode not in self.VALID_MODES:
            raise ValueError(f"mode must be one of {sorted(self.VALID_MODES)}")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        safe_limit = self._clamp_limit(limit)
        url = f"{self.base_url}/explore/projects"
        params = {
            "mode": mode,
            "q": "*",
            "language": self.DEFAULT_LANGUAGE,
            "limit": safe_limit,
            "offset": offset,
        }
        data = self._make_request(url, params=params)

        if data is None:
            return []
        if not isinstance(data, list):
            self.logger.warning("Unexpected project list response type: %s", type(data))
            return []

        self.logger.info("Fetched %d projects in %s mode", len(data), mode)
        return data

    def get_featured_projects(
        self,
        categories: Optional[List[str]] = None,
        max_per_category: int = 40,
    ) -> List[Dict[str, Any]]:
        """Fetch projects from Scratch featured/homepage endpoint.

        Args:
            categories: Featured category keys to include. None means all
                project categories.
            max_per_category: Maximum projects to take from each category.

        Returns:
            Deduplicated project dictionaries with normalized fields.

        Raises:
            ValueError: If an unsupported category is requested.
            requests.RequestException: If the network request fails.
        """
        if max_per_category <= 0:
            raise ValueError("max_per_category must be greater than 0")

        selected_categories = self._get_featured_categories(categories)
        url = f"{self.base_url}/proxy/featured"
        data = self._make_request(url)

        if data is None:
            return []
        if not isinstance(data, dict):
            self.logger.warning("Unexpected featured response type: %s", type(data))
            return []

        projects: List[Dict[str, Any]] = []
        seen_ids: set[int] = set()

        for category in selected_categories:
            category_projects = data.get(category, [])
            if not isinstance(category_projects, list):
                self.logger.warning(
                    "Unexpected featured category response type: %s=%s",
                    category,
                    type(category_projects),
                )
                continue

            for raw_project in category_projects[:max_per_category]:
                normalized = self._normalize_project(raw_project)
                if normalized is None:
                    continue

                project_id = normalized["id"]
                if project_id in seen_ids:
                    continue

                normalized["source_category"] = category
                seen_ids.add(project_id)
                projects.append(normalized)

        self.logger.info(
            "Fetched %d featured projects from %d categories",
            len(projects),
            len(selected_categories),
        )
        return projects

    def get_user_projects(
        self,
        username: str,
        limit: int = 40,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Fetch projects from a specific Scratch user.

        Args:
            username: Scratch username.
            limit: Number of projects to request, clamped to 1-40.
            offset: Result offset for pagination.

        Returns:
            List of project dictionaries.

        Raises:
            ValueError: If username is empty or offset is invalid.
            requests.RequestException: If the network request fails.
        """
        username = username.strip()
        if not username:
            raise ValueError("username must not be empty")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        safe_limit = self._clamp_limit(limit)
        safe_username = quote(username, safe="")
        url = f"{self.base_url}/users/{safe_username}/projects"
        params = {"limit": safe_limit, "offset": offset}
        data = self._make_request(url, params=params)

        if data is None:
            self.logger.info("No projects returned for user: %s", username)
            return []
        if not isinstance(data, list):
            self.logger.warning(
                "Unexpected user projects response type for %s: %s",
                username,
                type(data),
            )
            return []

        self.logger.info("Fetched %d projects from user %s", len(data), username)
        return data

    def get_user_projects_batch(
        self,
        username: str,
        total: int = 100,
        batch_size: int = 40,
    ) -> List[Dict[str, Any]]:
        """Fetch projects from a user with pagination.

        Args:
            username: Scratch username.
            total: Maximum total projects to fetch.
            batch_size: Projects per request, clamped to 1-40.

        Returns:
            Combined project list capped at total.

        Raises:
            ValueError: If total is negative.
            requests.RequestException: If a network request fails.
        """
        if total < 0:
            raise ValueError("total must be greater than or equal to 0")
        if total == 0:
            return []

        safe_batch_size = self._clamp_limit(batch_size)
        projects: List[Dict[str, Any]] = []

        while len(projects) < total:
            remaining = total - len(projects)
            current_limit = min(safe_batch_size, remaining)
            offset = len(projects)

            self.logger.info(
                "Fetching user projects batch: username=%s limit=%d offset=%d",
                username,
                current_limit,
                offset,
            )
            batch = self.get_user_projects(
                username=username,
                limit=current_limit,
                offset=offset,
            )
            if not batch:
                self.logger.info("No more projects returned for user %s", username)
                break

            projects.extend(batch)
            if len(projects) >= total:
                break

            self._wait_for_rate_limit()

        return projects[:total]

    def get_project_detail(self, project_id: int) -> Optional[Dict[str, Any]]:
        """Fetch detailed metadata for a single Scratch project.

        Args:
            project_id: Scratch project ID.

        Returns:
            Project detail dictionary, or None when the project is not found.

        Raises:
            ValueError: If project_id is not positive.
            requests.RequestException: If the network request fails.
        """
        if project_id <= 0:
            raise ValueError("project_id must be greater than 0")

        url = f"{self.base_url}/projects/{project_id}"
        data = self._make_request(url)

        if data is None:
            self.logger.warning("Project not found: %s", project_id)
            return None
        if not isinstance(data, dict):
            self.logger.warning(
                "Unexpected project detail response type: %s",
                type(data),
            )
            return None

        self.logger.info("Fetched project detail: %s", project_id)
        return data

    def search_projects(
        self,
        query: str,
        limit: int = 20,
        offset: int = 0,
        mode: str = "trending",
    ) -> Dict[str, Any]:
        """Search Scratch projects.

        Args:
            query: Search keyword.
            limit: Number of results to request, clamped to 1-40.
            offset: Result offset for pagination.
            mode: Search mode: all, trending, popular, or recent.

        Returns:
            Search result dictionary containing at least a projects list.

        Raises:
            ValueError: If query is empty or offset is invalid.
            requests.RequestException: If the network request fails.
        """
        if not query.strip():
            raise ValueError("query must not be empty")
        if mode not in self.VALID_MODES:
            raise ValueError(f"mode must be one of {sorted(self.VALID_MODES)}")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        safe_limit = self._clamp_limit(limit)
        url = f"{self.base_url}/search/projects"
        params = {
            "q": query,
            "mode": mode,
            "language": self.DEFAULT_LANGUAGE,
            "limit": safe_limit,
            "offset": offset,
        }
        data = self._make_request(url, params=params)

        if data is None:
            return {"projects": []}
        if isinstance(data, list):
            return {"projects": data}
        if not isinstance(data, dict):
            self.logger.warning("Unexpected search response type: %s", type(data))
            return {"projects": []}

        data.setdefault("projects", [])
        self.logger.info(
            "Search for %r returned %d projects",
            query,
            len(data["projects"]),
        )
        return data

    def get_projects_batch(
        self,
        mode: str = "all",
        total: int = 100,
        batch_size: int = 40,
    ) -> List[Dict[str, Any]]:
        """Fetch projects in batches using the explore endpoint.

        Args:
            mode: Explore mode: all, trending, popular, or recent.
            total: Total number of projects to fetch.
            batch_size: Number of projects per request, clamped to 1-40.

        Returns:
            Combined project list, capped at total.

        Raises:
            ValueError: If total is negative.
            requests.RequestException: If a network request fails.
        """
        if total < 0:
            raise ValueError("total must be greater than or equal to 0")
        if total == 0:
            return []

        safe_batch_size = self._clamp_limit(batch_size)
        projects: List[Dict[str, Any]] = []

        while len(projects) < total:
            remaining = total - len(projects)
            current_limit = min(safe_batch_size, remaining)
            offset = len(projects)

            self.logger.info(
                "Fetching projects batch: mode=%s limit=%d offset=%d",
                mode,
                current_limit,
                offset,
            )
            batch = self.get_projects(mode=mode, limit=current_limit, offset=offset)
            if not batch:
                self.logger.info("No more projects returned by Scratch API")
                break

            projects.extend(batch)
            if len(projects) >= total:
                break

            self._wait_for_rate_limit()

        return projects[:total]

    def _make_request(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        method: str = "GET",
    ) -> Optional[JsonResponse]:
        """Send an HTTP request and parse the JSON response.

        Args:
            url: Full request URL.
            params: Optional query parameters.
            method: HTTP method. Only GET is currently supported.

        Returns:
            Parsed JSON dictionary/list, or None for 404 and JSON parsing failures.

        Raises:
            ValueError: If method is unsupported.
            requests.RequestException: If the request fails.
        """
        if method.upper() != "GET":
            raise ValueError("ScratchAPIClient currently supports GET requests only")

        self.logger.debug("Requesting: %s with params: %s", url, params)

        try:
            timeout = (self.connect_timeout, self.timeout)
            response = self.session.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except requests.ConnectTimeout:
            self.logger.error(
                "Connect timeout after %ds: %s",
                self.connect_timeout,
                url,
            )
            raise
        except requests.ReadTimeout:
            self.logger.error(
                "Read timeout after %ds: %s (params=%s)",
                self.timeout,
                url,
                params,
            )
            raise
        except requests.Timeout:
            self.logger.error("Request timeout: %s", url)
            raise
        except requests.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else None
            if status_code == 404:
                self.logger.warning("Resource not found: %s", url)
                return None
            if status_code == 429:
                self.logger.warning("Rate limit exceeded: %s", url)
            else:
                self.logger.error("HTTP error %s: %s", status_code, url)
            raise
        except requests.RequestException as exc:
            self.logger.error("Request failed: %s: %s", url, exc)
            raise
        except (json.JSONDecodeError, ValueError) as exc:
            self.logger.error("Failed to parse JSON response from %s: %s", url, exc)
            return None

    def _wait_for_rate_limit(self, wait_time: int = 1) -> None:
        """Wait before the next API request to reduce rate-limit pressure.

        Args:
            wait_time: Number of seconds to sleep.
        """
        self.logger.debug("Waiting %d seconds to avoid rate limits", wait_time)
        time.sleep(wait_time)

    def close(self) -> None:
        """Close the underlying requests session."""
        self.session.close()
        self.logger.debug("Scratch API session closed")

    def __enter__(self) -> "ScratchAPIClient":
        """Return this client when entering a context manager."""
        return self

    def __exit__(
        self,
        exc_type: object,
        exc_val: object,
        exc_tb: object,
    ) -> None:
        """Close this client when exiting a context manager."""
        self.close()

    def _clamp_limit(self, limit: int) -> int:
        """Clamp an API limit value to the Scratch-supported range.

        Args:
            limit: Requested result limit.

        Returns:
            Limit constrained to 1 through 40.
        """
        return max(1, min(limit, self.MAX_LIMIT))

    def _get_featured_categories(
        self,
        categories: Optional[List[str]],
    ) -> List[str]:
        """Resolve and validate requested featured category keys."""
        if categories is None:
            return list(self.FEATURED_PROJECT_CATEGORIES)

        selected: List[str] = []
        valid_categories = set(self.FEATURED_PROJECT_CATEGORIES)
        for category in categories:
            if category == self.FEATURED_STUDIO_CATEGORY:
                self.logger.info("Skipping non-project featured category: %s", category)
                continue
            if category not in valid_categories:
                raise ValueError(
                    "featured category must be one of "
                    f"{sorted(valid_categories)}"
                )
            selected.append(category)

        return selected

    def _normalize_project(
        self,
        project: Any,
    ) -> Optional[Dict[str, Any]]:
        """Normalize a project dictionary for downstream downloader code."""
        if not isinstance(project, dict):
            self.logger.warning("Skipping malformed project entry: %s", type(project))
            return None

        normalized = dict(project)
        try:
            normalized["id"] = int(normalized["id"])
        except (KeyError, TypeError, ValueError):
            self.logger.warning("Skipping project without a valid id: %s", project)
            return None

        normalized["title"] = str(normalized.get("title") or "")
        creator = normalized.get("creator")
        if "author" not in normalized and creator:
            if isinstance(creator, dict):
                username = creator.get("username") or creator.get("name")
            else:
                username = str(creator)
            normalized["author"] = {"username": username}

        return normalized

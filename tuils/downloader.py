"""Project file downloader for Scratch .sb3 projects."""

from __future__ import annotations

import json
import logging
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

import requests
from tqdm import tqdm

try:
    from .utils import sanitize_filename
except ImportError:
    from utils import sanitize_filename


class DownloadResult:
    """Result of a single Scratch project download."""

    def __init__(
        self,
        project_id: int,
        success: bool,
        filepath: Optional[str] = None,
        file_size: Optional[int] = None,
        error: Optional[str] = None,
        download_time: Optional[str] = None,
        skipped: bool = False,
    ) -> None:
        """Initialize a download result.

        Args:
            project_id: Scratch project ID.
            success: Whether the download succeeded.
            filepath: Saved file path when available.
            file_size: Saved file size in bytes when available.
            error: Error message when the download failed.
            download_time: ISO timestamp for the download attempt.
            skipped: Whether an existing file was reused.
        """
        self.project_id = project_id
        self.success = success
        self.filepath = filepath
        self.file_size = file_size
        self.error = error
        self.download_time = download_time
        self.skipped = skipped

    def to_dict(self) -> Dict[str, Any]:
        """Convert this result to a serializable dictionary."""
        return {
            "project_id": self.project_id,
            "success": self.success,
            "filepath": self.filepath,
            "file_size": self.file_size,
            "error": self.error,
            "download_time": self.download_time,
            "skipped": self.skipped,
        }


class ProjectDownloader:
    """Downloader for Scratch project files."""

    def __init__(
        self,
        output_dir: str,
        base_url: str = "https://projects.scratch.mit.edu",
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        """Initialize the project downloader.

        Args:
            output_dir: Directory where .sb3 files will be saved.
            base_url: Scratch project download base URL.
            timeout: Download timeout in seconds.
            max_retries: Maximum number of retry attempts after the first attempt.
        """
        self.output_dir = Path(output_dir)
        self.base_url = base_url.rstrip("/")
        self.api_base_url = "https://api.scratch.mit.edu"
        self.timeout = timeout
        self.max_retries = max_retries
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": "ScratchDownloader/1.0 (Educational Purpose)"}
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def download_project(
        self,
        project_id: int,
        project_info: Optional[Dict[str, Any]] = None,
    ) -> DownloadResult:
        """Download one Scratch project.

        Args:
            project_id: Scratch project ID.
            project_info: Optional project metadata used for filename generation.

        Returns:
            DownloadResult describing success, failure, or skip status.
        """
        download_time = datetime.now().isoformat()

        try:
            if project_id <= 0:
                raise ValueError("project_id must be greater than 0")

            existing = self._check_existing(project_id)
            if existing is not None:
                file_size = existing.stat().st_size
                self.logger.info(
                    "Skipping existing project %s: %s",
                    project_id,
                    existing,
                )
                return DownloadResult(
                    project_id=project_id,
                    success=True,
                    filepath=str(existing),
                    file_size=file_size,
                    download_time=download_time,
                    skipped=True,
                )

            filepath = self._get_filepath(project_id, project_info)
            url = f"{self.base_url}/{project_id}"
            success, file_size, error = self._download_file(url, filepath, project_id)

            return DownloadResult(
                project_id=project_id,
                success=success,
                filepath=str(filepath) if success else None,
                file_size=file_size,
                error=error,
                download_time=download_time,
            )
        except Exception as exc:
            self.logger.error("Failed to download project %s: %s", project_id, exc)
            return DownloadResult(
                project_id=project_id,
                success=False,
                error=str(exc),
                download_time=download_time,
            )

    def download_batch(
        self,
        project_list: List[Dict[str, Any]],
        concurrent: int = 5,
        show_progress: bool = True,
    ) -> Dict[str, Any]:
        """Download multiple Scratch projects concurrently.

        Args:
            project_list: Project dictionaries containing an id field.
            concurrent: Number of worker threads.
            show_progress: Whether to show a tqdm progress bar.

        Returns:
            Download statistics and per-project results.
        """
        if concurrent <= 0:
            raise ValueError("concurrent must be greater than 0")

        results: List[DownloadResult] = []
        failed_ids: List[int] = []
        skipped = 0

        with ThreadPoolExecutor(max_workers=concurrent) as executor:
            futures = {}
            for project in project_list:
                project_id = self._parse_project_id(project)
                if project_id is None:
                    result = DownloadResult(
                        project_id=0,
                        success=False,
                        error="project is missing a valid id",
                        download_time=datetime.now().isoformat(),
                    )
                    results.append(result)
                    failed_ids.append(0)
                    continue
                futures[
                    executor.submit(self.download_project, project_id, project)
                ] = project

            progress_bar = None
            if show_progress:
                progress_bar = tqdm(total=len(futures), desc="Downloading")

            try:
                for future in as_completed(futures):
                    result = future.result()
                    results.append(result)
                    if result.skipped:
                        skipped += 1
                    if not result.success:
                        failed_ids.append(result.project_id)
                    if progress_bar is not None:
                        progress_bar.update(1)
            finally:
                if progress_bar is not None:
                    progress_bar.close()

        success = sum(1 for result in results if result.success and not result.skipped)
        failed = sum(1 for result in results if not result.success)
        total = len(project_list)
        missing_ids = total - len(results)
        failed += missing_ids

        stats: Dict[str, Any] = {
            "total": total,
            "success": success,
            "failed": failed,
            "skipped": skipped,
            "results": results,
            "failed_ids": failed_ids,
        }
        self.logger.info(
            "Download batch complete: total=%d success=%d failed=%d skipped=%d",
            total,
            success,
            failed,
            skipped,
        )
        return stats

    def _download_file(
        self,
        url: str,
        filepath: Path,
        project_id: int,
    ) -> tuple[bool, Optional[int], Optional[str]]:
        """Download a file to disk with retries.

        Args:
            url: Download URL.
            filepath: Destination path.
            project_id: Scratch project ID for logging.

        Returns:
            Tuple of (success, file_size, error_message).
        """
        filepath.parent.mkdir(parents=True, exist_ok=True)
        attempts = self.max_retries + 1

        for attempt in range(1, attempts + 1):
            try:
                self.logger.debug(
                    "Building .sb3 for project %s from %s, attempt %d/%d",
                    project_id,
                    url,
                    attempt,
                    attempts,
                )
                success, error = self._build_sb3(project_id, filepath, url)
                if not success:
                    raise IOError(error or "failed to build .sb3 file")

                file_size = filepath.stat().st_size
                if file_size <= 0:
                    raise IOError("downloaded file is empty")

                self.logger.info(
                    "Downloaded project %s to %s (%d bytes)",
                    project_id,
                    filepath,
                    file_size,
                )
                return True, file_size, None
            except (
                requests.Timeout,
                requests.HTTPError,
                requests.RequestException,
                OSError,
            ) as exc:
                error = str(exc)
                self.logger.warning(
                    "Download failed for project %s, attempt %d/%d: %s",
                    project_id,
                    attempt,
                    attempts,
                    error,
                )
                self._remove_partial_file(filepath)
                if attempt < attempts:
                    time.sleep(min(2 ** (attempt - 1), 8))
                    continue
                return False, None, error

        return False, None, "download failed"

    def _build_sb3(
        self,
        project_id: int,
        filepath: Path,
        project_json_url: str,
    ) -> tuple[bool, Optional[str]]:
        """Download project.json and assets, then package them as an .sb3 ZIP.

        Args:
            project_id: Scratch project ID.
            filepath: Destination .sb3 filepath.
            project_json_url: URL returning the Scratch project JSON.

        Returns:
            Tuple of (success, error_message).
        """
        try:
            project_data = self._fetch_project_json(project_id, project_json_url)
        except (
            requests.Timeout,
            requests.HTTPError,
            requests.RequestException,
            json.JSONDecodeError,
            ValueError,
        ) as exc:
            self.logger.error(
                "Failed to fetch project.json for %s: %s",
                project_id,
                exc,
            )
            return False, str(exc)

        assets = self._extract_assets(project_data)
        self.logger.debug("Project %s has %d assets", project_id, len(assets))

        try:
            with zipfile.ZipFile(filepath, "w", zipfile.ZIP_DEFLATED) as zip_file:
                project_json = json.dumps(
                    project_data,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                zip_file.writestr("project.json", project_json)

                failed_assets = self._write_assets_to_zip(zip_file, sorted(assets))
                if failed_assets:
                    self.logger.warning(
                        "Project %s: %d/%d assets failed",
                        project_id,
                        len(failed_assets),
                        len(assets),
                    )

            return True, None
        except (OSError, zipfile.BadZipFile, RuntimeError, ValueError) as exc:
            self.logger.error("Failed to build .sb3 for %s: %s", project_id, exc)
            self._remove_partial_file(filepath)
            return False, str(exc)

    def _fetch_project_json(
        self,
        project_id: int,
        project_json_url: str,
    ) -> Dict[str, Any]:
        """Fetch and parse the Scratch project JSON.

        Args:
            project_id: Scratch project ID.
            project_json_url: URL returning project JSON.

        Returns:
            Parsed project JSON dictionary.

        Raises:
            requests.RequestException: If the request fails.
            ValueError: If the response is not a JSON object.
        """
        response = self.session.get(project_json_url, timeout=self.timeout)
        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            if self._is_missing_project_token_error(exc):
                token = self._get_project_token(project_id)
                token_url = f"{project_json_url}?token={token}"
                response = self.session.get(token_url, timeout=self.timeout)
                response.raise_for_status()
            else:
                raise

        project_data = response.json()

        if not isinstance(project_data, dict):
            raise ValueError(f"project {project_id} JSON is not an object")
        return project_data

    def _is_missing_project_token_error(self, exc: requests.HTTPError) -> bool:
        """Check whether an HTTP error indicates a missing project token.

        Args:
            exc: HTTP error raised by requests.

        Returns:
            True when Scratch rejected the project request due to a missing token.
        """
        response = exc.response
        if response is None or response.status_code != 403:
            return False

        try:
            body = response.text.lower()
        except AttributeError:
            body = ""
        return "missing" in body or "token" in body

    def _get_project_token(self, project_id: int) -> str:
        """Fetch a temporary project token from the Scratch metadata API.

        Args:
            project_id: Scratch project ID.

        Returns:
            Project token string.

        Raises:
            requests.RequestException: If the metadata request fails.
            ValueError: If the metadata response does not contain a token.
        """
        metadata_url = f"{self.api_base_url}/projects/{project_id}"
        response = self.session.get(metadata_url, timeout=self.timeout)
        response.raise_for_status()
        metadata = response.json()

        if not isinstance(metadata, dict):
            raise ValueError(f"metadata for project {project_id} is not an object")

        token = metadata.get("project_token")
        if not isinstance(token, str) or not token:
            raise ValueError(f"metadata for project {project_id} has no project_token")

        return token

    def _extract_assets(self, project_data: Dict[str, Any]) -> Set[str]:
        """Extract md5ext asset filenames from a project JSON dictionary.

        Args:
            project_data: Scratch project JSON.

        Returns:
            Set of asset md5ext filenames.
        """
        assets: Set[str] = set()
        targets = project_data.get("targets", [])
        if not isinstance(targets, list):
            return assets

        for target in targets:
            if not isinstance(target, dict):
                continue
            for asset_group in ("costumes", "sounds"):
                entries = target.get(asset_group, [])
                if not isinstance(entries, list):
                    continue
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    md5ext = entry.get("md5ext")
                    if isinstance(md5ext, str) and md5ext:
                        assets.add(md5ext)

        return assets

    def _write_assets_to_zip(
        self,
        zip_file: zipfile.ZipFile,
        assets: Iterable[str],
    ) -> List[str]:
        """Download assets and write them into the .sb3 ZIP.

        Args:
            zip_file: Open ZIP file for writing.
            assets: Asset md5ext filenames.

        Returns:
            Asset filenames that failed to download.
        """
        failed_assets: List[str] = []
        for asset in assets:
            try:
                self._write_asset_to_zip(zip_file, asset)
            except requests.HTTPError as exc:
                status_code = (
                    exc.response.status_code
                    if exc.response is not None
                    else "unknown"
                )
                self.logger.warning(
                    "Failed to download asset %s: HTTP %s",
                    asset,
                    status_code,
                )
                failed_assets.append(asset)
            except (requests.RequestException, OSError) as exc:
                self.logger.warning("Failed to download asset %s: %s", asset, exc)
                failed_assets.append(asset)

        return failed_assets

    def _write_asset_to_zip(
        self,
        zip_file: zipfile.ZipFile,
        asset: str,
    ) -> None:
        """Stream one Scratch asset into an open ZIP file.

        Args:
            zip_file: Open ZIP file for writing.
            asset: Asset md5ext filename.

        Raises:
            requests.RequestException: If the asset request fails.
            OSError: If writing to the ZIP fails.
        """
        asset_url = (
            "https://assets.scratch.mit.edu/internalapi/asset/"
            f"{asset}/get/"
        )
        with self.session.get(
            asset_url,
            stream=True,
            timeout=self.timeout,
        ) as response:
            response.raise_for_status()
            with zip_file.open(asset, "w") as asset_file:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        asset_file.write(chunk)

    def _check_existing(self, project_id: int) -> Optional[Path]:
        """Check whether a valid downloaded file already exists.

        Args:
            project_id: Scratch project ID.

        Returns:
            Existing .sb3 path when present and non-empty, otherwise None.
        """
        simple_path = self.output_dir / f"{project_id}.sb3"
        if simple_path.exists() and simple_path.stat().st_size > 0:
            self.logger.debug("Found existing project file: %s", simple_path)
            return simple_path

        pattern = f"{project_id}_*.sb3"
        for filepath in self.output_dir.glob(pattern):
            if filepath.is_file() and filepath.stat().st_size > 0:
                self.logger.debug("Found existing titled project file: %s", filepath)
                return filepath

        return None

    def _get_filepath(
        self,
        project_id: int,
        project_info: Optional[Dict[str, Any]] = None,
    ) -> Path:
        """Build the destination filepath for a project.

        Args:
            project_id: Scratch project ID.
            project_info: Optional project metadata containing title.

        Returns:
            Destination .sb3 filepath.
        """
        title = ""
        if project_info:
            title = str(project_info.get("title") or "").strip()

        if title:
            prefix = f"{project_id}_"
            extension = ".sb3"
            max_title_length = max(1, 255 - len(prefix) - len(extension))
            safe_title = sanitize_filename(title, max_title_length)
            return self.output_dir / f"{prefix}{safe_title}{extension}"

        return self.output_dir / f"{project_id}.sb3"

    def get_statistics(self) -> Dict[str, int]:
        """Scan the output directory for downloaded .sb3 statistics.

        Returns:
            Download count and total file size in bytes.
        """
        files = [
            filepath
            for filepath in self.output_dir.glob("*.sb3")
            if filepath.is_file() and filepath.stat().st_size > 0
        ]
        total_size = sum(filepath.stat().st_size for filepath in files)
        return {"total_downloaded": len(files), "total_size": total_size}

    def close(self) -> None:
        """Close the underlying requests session."""
        self.session.close()
        self.logger.debug("Downloader session closed")

    def __enter__(self) -> "ProjectDownloader":
        """Return this downloader when entering a context manager."""
        return self

    def __exit__(
        self,
        exc_type: object,
        exc_val: object,
        exc_tb: object,
    ) -> None:
        """Close this downloader when exiting a context manager."""
        self.close()

    def _remove_partial_file(self, filepath: Path) -> None:
        """Remove a partial download file if it exists.

        Args:
            filepath: Path to the partial file.
        """
        try:
            if filepath.exists():
                filepath.unlink()
        except OSError as exc:
            self.logger.warning("Failed to remove partial file %s: %s", filepath, exc)

    def _parse_project_id(self, project: Dict[str, Any]) -> Optional[int]:
        """Parse a project ID from a project dictionary.

        Args:
            project: Project dictionary from the Scratch API.

        Returns:
            Parsed positive project ID, or None when invalid.
        """
        try:
            project_id = int(project["id"])
        except (KeyError, TypeError, ValueError):
            return None

        if project_id <= 0:
            return None
        return project_id

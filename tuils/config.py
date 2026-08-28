"""Configuration management for the Scratch project batch downloader."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class Config:
    """Scratch downloader configuration values."""

    # Download settings
    output_dir: str = "./scratch_projects"
    max_projects: int = 100
    concurrent_downloads: int = 5

    # API settings
    api_base_url: str = "https://api.scratch.mit.edu"
    project_base_url: str = "https://projects.scratch.mit.edu"
    connect_timeout: int = 10
    request_timeout: int = 60
    max_retries: int = 5
    backoff_factor: float = 2.0

    # Source settings
    source: str = "explore"
    featured_categories: Optional[List[str]] = None
    target_users: List[str] = field(default_factory=list)
    max_per_category: int = 40

    # Filter settings
    filter_mode: str = "all"
    sort_mode: str = "trending"
    min_views: int = 0
    min_loves: int = 0
    min_remixes: int = 0

    # Logging settings
    log_level: str = "INFO"
    log_file: str = "download.log"

    @classmethod
    def load_from_file(cls, filepath: str) -> "Config":
        """Load configuration from a JSON file.

        Args:
            filepath: Path to the JSON configuration file.

        Returns:
            Loaded Config instance, or a default Config when loading fails.
        """
        path = Path(filepath)
        if not path.exists():
            print(f"Warning: config file not found: {filepath}. Using defaults.")
            return cls()

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            print(
                f"Warning: failed to load config file {filepath}: {exc}. "
                "Using defaults."
            )
            return cls()

        if not isinstance(data, dict):
            print(
                f"Warning: config file {filepath} does not contain an object. "
                "Using defaults."
            )
            return cls()

        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        """Create a configuration object from a dictionary.

        Args:
            data: Raw configuration dictionary.

        Returns:
            Config object populated with known fields.
        """
        valid_fields = cls.__dataclass_fields__
        filtered_data = {
            key: value
            for key, value in data.items()
            if key in valid_fields
        }

        return cls(**filtered_data)

    def to_dict(self) -> dict:
        """Convert this configuration to a serializable dictionary.

        Returns:
            Dictionary representation of the configuration.
        """
        return asdict(self)

    def save_to_file(self, filepath: str) -> None:
        """Save configuration to a formatted JSON file.

        Args:
            filepath: Destination path for the JSON configuration file.

        Raises:
            OSError: If the file cannot be written.
        """
        try:
            path = Path(filepath)
            if path.parent != Path("."):
                path.parent.mkdir(parents=True, exist_ok=True)

            with path.open("w", encoding="utf-8") as file:
                json.dump(self.to_dict(), file, ensure_ascii=False, indent=4)
                file.write("\n")
        except OSError as exc:
            raise OSError(f"Failed to save config file {filepath}: {exc}") from exc

    def validate(self) -> tuple[bool, Optional[str]]:
        """Validate configuration values.

        Returns:
            Tuple of (is_valid, error_message). error_message is None when valid.
        """
        valid_filter_modes = {"all", "trending", "popular", "recent"}
        valid_log_levels = {"DEBUG", "INFO", "WARNING", "ERROR"}
        valid_sources = {"explore", "featured", "users"}

        positive_int_fields = {
            "max_projects": self.max_projects,
            "concurrent_downloads": self.concurrent_downloads,
            "connect_timeout": self.connect_timeout,
            "request_timeout": self.request_timeout,
            "max_per_category": self.max_per_category,
        }
        non_negative_int_fields = {
            "max_retries": self.max_retries,
            "min_views": self.min_views,
            "min_loves": self.min_loves,
            "min_remixes": self.min_remixes,
        }

        for field_name, value in positive_int_fields.items():
            if not isinstance(value, int) or isinstance(value, bool):
                return False, f"{field_name} must be an integer"
            if value <= 0:
                return False, f"{field_name} must be greater than 0"

        for field_name, value in non_negative_int_fields.items():
            if not isinstance(value, int) or isinstance(value, bool):
                return False, f"{field_name} must be an integer"
            if value < 0:
                return False, f"{field_name} must be greater than or equal to 0"

        if not isinstance(self.backoff_factor, (int, float)):
            return False, "backoff_factor must be a number"
        if isinstance(self.backoff_factor, bool) or self.backoff_factor <= 0:
            return False, "backoff_factor must be greater than 0"

        if self.filter_mode not in valid_filter_modes:
            return False, f"filter_mode must be one of {sorted(valid_filter_modes)}"

        if self.source not in valid_sources:
            return False, f"source must be one of {sorted(valid_sources)}"

        if self.source == "users" and not self.target_users:
            return False, "target_users must not be empty when source is users"

        if not isinstance(self.log_level, str):
            return False, "log_level must be a string"

        if self.log_level.upper() not in valid_log_levels:
            return False, f"log_level must be one of {sorted(valid_log_levels)}"

        return True, None

    def get_output_paths(self) -> dict[str, str]:
        """Build the downloader output directory paths.

        Returns:
            Mapping for project files, metadata files, and log files.
        """
        output_path = Path(self.output_dir)
        return {
            "projects_dir": str(output_path / "projects"),
            "metadata_dir": str(output_path / "metadata"),
            "logs_dir": str(output_path / "logs"),
        }

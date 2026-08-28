"""Utility helpers for the Scratch project batch downloader."""

from __future__ import annotations

import logging
import re
from pathlib import Path


_INVALID_FILENAME_PATTERN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}


def setup_logging(log_level: str = "INFO", log_file: str = "download.log") -> None:
    """Configure application logging to write to both console and file.

    Args:
        log_level: Logging level name, such as DEBUG, INFO, WARNING, or ERROR.
        log_file: Path to the log file.
    """
    level = getattr(logging, log_level.upper(), logging.INFO)
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    root_logger.addHandler(console_handler)

    try:
        log_path = Path(log_file)
        if log_path.parent != Path("."):
            log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(level)
        root_logger.addHandler(file_handler)
    except OSError as exc:
        root_logger.warning("Failed to create log file %s: %s", log_file, exc)


def create_directory(path: str) -> bool:
    """Create a directory and any missing parents.

    Args:
        path: Directory path to create.

    Returns:
        True when the directory was newly created, otherwise False.
    """
    try:
        directory = Path(path)
        if directory.exists():
            return False

        directory.mkdir(parents=True, exist_ok=True)
        return True
    except OSError as exc:
        logging.getLogger(__name__).error("Failed to create directory %s: %s", path, exc)
        return False


def sanitize_filename(name: str, max_length: int = 200) -> str:
    """Remove characters that are unsafe in Windows and Unix filenames.

    Args:
        name: Original filename.
        max_length: Maximum length for the sanitized filename.

    Returns:
        A filesystem-safe filename, or "untitled" when no usable name remains.
    """
    if max_length <= 0:
        return "untitled"

    sanitized = _INVALID_FILENAME_PATTERN.sub("_", name).strip()
    sanitized = re.sub(r"\s+", " ", sanitized).strip(" .")

    if not sanitized:
        sanitized = "untitled"

    stem = sanitized.split(".", 1)[0].upper()
    if stem in _WINDOWS_RESERVED_NAMES:
        sanitized = f"_{sanitized}"

    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length].rstrip(" .")

    return sanitized or "untitled"


def format_file_size(size_bytes: int) -> str:
    """Format a byte count with a readable unit.

    Args:
        size_bytes: File size in bytes.

    Returns:
        Human-readable file size, such as "1.50 MB".

    Raises:
        ValueError: If size_bytes is negative.
    """
    if size_bytes < 0:
        raise ValueError("size_bytes must be greater than or equal to 0")

    size = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.2f} {unit}"
        size /= 1024

    return f"{size:.2f} GB"


def filter_projects(
    projects: list[dict],
    min_views: int = 0,
    min_loves: int = 0,
    min_remixes: int = 0,
) -> list[dict]:
    """Filter Scratch project dictionaries by minimum statistics.

    Args:
        projects: Project dictionaries, each optionally containing a stats field.
        min_views: Minimum required view count.
        min_loves: Minimum required love count.
        min_remixes: Minimum required remix count.

    Returns:
        Projects whose stats meet all minimum thresholds.
    """
    filtered_projects: list[dict] = []

    for project in projects:
        stats = project.get("stats") or {}
        views = int(stats.get("views") or 0)
        loves = int(stats.get("loves") or 0)
        remixes = int(stats.get("remixes") or 0)

        if views < min_views:
            continue
        if loves < min_loves:
            continue
        if remixes < min_remixes:
            continue

        filtered_projects.append(project)

    return filtered_projects

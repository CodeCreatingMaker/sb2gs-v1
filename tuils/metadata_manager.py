"""Metadata storage and reporting helpers for downloaded Scratch projects."""

from __future__ import annotations

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from .utils import format_file_size, sanitize_filename
except ImportError:
    from utils import format_file_size, sanitize_filename


class MetadataManager:
    """Manager for Scratch project metadata files."""

    def __init__(self, output_dir: str) -> None:
        """Initialize the metadata manager.

        Args:
            output_dir: Root output directory for the downloader.
        """
        self.output_dir = Path(output_dir)
        self.metadata_dir = self.output_dir / "metadata"
        self.logger = logging.getLogger(__name__)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)

    def save_metadata(
        self,
        project_id: int,
        metadata: Dict[str, Any],
        download_info: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Save metadata for one project as a JSON file.

        Args:
            project_id: Scratch project ID.
            metadata: Project metadata fetched from the API.
            download_info: Optional download information to embed.

        Returns:
            True when the metadata file is saved successfully.
        """
        try:
            payload = dict(metadata)
            payload["project_id"] = project_id
            payload["saved_at"] = datetime.now().isoformat()
            if download_info is not None:
                payload["download_info"] = dict(download_info)

            filepath = self.metadata_dir / f"{project_id}.json"
            with filepath.open("w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False, indent=2)
                file.write("\n")

            self.logger.debug(
                "Saved metadata for project %s to %s",
                project_id,
                filepath,
            )
            return True
        except (OSError, TypeError, ValueError) as exc:
            self.logger.error(
                "Failed to save metadata for project %s: %s",
                project_id,
                exc,
            )
            return False

    def load_metadata(self, project_id: int) -> Optional[Dict[str, Any]]:
        """Load metadata for one project.

        Args:
            project_id: Scratch project ID.

        Returns:
            Parsed metadata dictionary, or None when unavailable.
        """
        filepath = self.metadata_dir / f"{project_id}.json"
        if not filepath.exists():
            self.logger.debug("Metadata file does not exist: %s", filepath)
            return None

        try:
            with filepath.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            self.logger.error("Failed to load metadata file %s: %s", filepath, exc)
            return None

        if not isinstance(data, dict):
            self.logger.warning("Metadata file is not a JSON object: %s", filepath)
            return None

        return data

    def save_batch_index(
        self,
        metadata_list: List[Dict[str, Any]],
        filename: str = "index.json",
    ) -> bool:
        """Save a compact index for a batch of projects.

        Args:
            metadata_list: Full metadata dictionaries.
            filename: Index filename.

        Returns:
            True when the index is saved successfully.
        """
        try:
            projects = [
                self._extract_index_entry(metadata)
                for metadata in metadata_list
            ]
            total_size = sum(int(project.get("file_size") or 0) for project in projects)
            payload = {
                "meta": {
                    "total_projects": len(projects),
                    "total_size": total_size,
                    "created_at": datetime.now().isoformat(),
                },
                "projects": projects,
            }

            filepath = self.metadata_dir / sanitize_filename(filename)
            with filepath.open("w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False, indent=2)
                file.write("\n")

            self.logger.info("Saved batch index to %s", filepath)
            return True
        except (OSError, TypeError, ValueError) as exc:
            self.logger.error("Failed to save batch index %s: %s", filename, exc)
            return False

    def get_downloaded_ids(self) -> List[int]:
        """Return project IDs that have metadata files.

        Returns:
            Sorted list of project IDs.
        """
        project_ids: List[int] = []
        for filepath in self.metadata_dir.glob("*.json"):
            if filepath.stem in {"index", "summary"}:
                continue
            try:
                project_ids.append(int(filepath.stem))
            except ValueError:
                self.logger.debug("Skipping non-project metadata file: %s", filepath)

        return sorted(project_ids)

    def load_batch_index(
        self,
        filename: str = "index.json",
    ) -> Optional[Dict[str, Any]]:
        """Load a batch index JSON file.

        Args:
            filename: Index filename.

        Returns:
            Parsed index data, or None when unavailable.
        """
        filepath = self.metadata_dir / sanitize_filename(filename)
        if not filepath.exists():
            return None

        try:
            with filepath.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            self.logger.error("Failed to load batch index %s: %s", filepath, exc)
            return None

        if not isinstance(data, dict):
            self.logger.warning("Batch index is not a JSON object: %s", filepath)
            return None

        return data

    def generate_summary(self) -> Dict[str, Any]:
        """Generate and save a summary from all project metadata files.

        Returns:
            Summary statistics dictionary.
        """
        metadata_items = self._load_all_project_metadata()
        total_size = 0
        authors: Dict[str, int] = {}
        categories: Dict[str, int] = {}
        dates: List[str] = []

        for metadata in metadata_items:
            download_info = metadata.get("download_info") or {}
            total_size += int(download_info.get("file_size") or 0)

            author = metadata.get("author") or {}
            username = str(author.get("username") or "unknown")
            authors[username] = authors.get(username, 0) + 1

            category = metadata.get("category") or metadata.get("type")
            if category:
                category_name = str(category)
                categories[category_name] = categories.get(category_name, 0) + 1

            created = (metadata.get("history") or {}).get("created")
            if created:
                dates.append(str(created))

        date_range = {
            "start": min(dates) if dates else None,
            "end": max(dates) if dates else None,
        }
        summary = {
            "total_projects": len(metadata_items),
            "total_size": total_size,
            "total_size_formatted": format_file_size(total_size),
            "authors": dict(sorted(authors.items())),
            "categories": dict(sorted(categories.items())),
            "date_range": date_range,
            "generated_at": datetime.now().isoformat(),
        }

        filepath = self.output_dir / "summary.json"
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            with filepath.open("w", encoding="utf-8") as file:
                json.dump(summary, file, ensure_ascii=False, indent=2)
                file.write("\n")
        except OSError as exc:
            self.logger.error("Failed to save summary %s: %s", filepath, exc)

        return summary

    def export_csv(self, output_file: str = "projects.csv") -> bool:
        """Export project metadata to a CSV file.

        Args:
            output_file: CSV filename or path.

        Returns:
            True when the CSV is exported successfully.
        """
        metadata_items = self._load_all_project_metadata()
        output_path = Path(output_file)
        if not output_path.is_absolute():
            output_path = self.output_dir / output_path

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "project_id",
                        "title",
                        "author",
                        "views",
                        "loves",
                        "favorites",
                        "remixes",
                        "file_size",
                    ],
                )
                writer.writeheader()
                for metadata in metadata_items:
                    writer.writerow(self._extract_csv_row(metadata))

            self.logger.info("Exported project CSV to %s", output_path)
            return True
        except OSError as exc:
            self.logger.error("Failed to export CSV %s: %s", output_path, exc)
            return False

    def _extract_index_entry(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract compact fields for the batch index.

        Args:
            metadata: Full project metadata.

        Returns:
            Compact index entry.
        """
        author = metadata.get("author") or {}
        download_info = metadata.get("download_info") or {}
        project_id = metadata.get("project_id", metadata.get("id"))
        return {
            "project_id": project_id,
            "title": metadata.get("title", ""),
            "author": author.get("username", "unknown"),
            "stats": metadata.get("stats", {}),
            "filepath": download_info.get("filepath"),
            "file_size": download_info.get("file_size"),
        }

    def _load_all_project_metadata(self) -> List[Dict[str, Any]]:
        """Load all per-project metadata files.

        Returns:
            List of metadata dictionaries sorted by project ID.
        """
        items: List[Dict[str, Any]] = []
        for project_id in self.get_downloaded_ids():
            metadata = self.load_metadata(project_id)
            if metadata is not None:
                items.append(metadata)
        return items

    def _extract_csv_row(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract a row for CSV export.

        Args:
            metadata: Full project metadata.

        Returns:
            CSV row dictionary.
        """
        author = metadata.get("author") or {}
        stats = metadata.get("stats") or {}
        download_info = metadata.get("download_info") or {}
        return {
            "project_id": metadata.get("project_id", metadata.get("id")),
            "title": metadata.get("title", ""),
            "author": author.get("username", "unknown"),
            "views": stats.get("views", 0),
            "loves": stats.get("loves", 0),
            "favorites": stats.get("favorites", 0),
            "remixes": stats.get("remixes", 0),
            "file_size": download_info.get("file_size", 0),
        }

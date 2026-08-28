"""Command-line entry point for the Scratch project batch downloader."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from .api_client import ScratchAPIClient
    from .config import Config
    from .downloader import DownloadResult, ProjectDownloader
    from .metadata_manager import MetadataManager
    from .utils import (
        create_directory,
        filter_projects,
        format_file_size,
        setup_logging,
    )
except ImportError:
    from api_client import ScratchAPIClient
    from config import Config
    from downloader import DownloadResult, ProjectDownloader
    from metadata_manager import MetadataManager
    from utils import (
        create_directory,
        filter_projects,
        format_file_size,
        setup_logging,
    )


class ScratchDownloaderApp:
    """Scratch downloader application orchestration."""

    def __init__(self, config: Config) -> None:
        """Initialize the application.

        Args:
            config: Downloader configuration.

        Raises:
            ValueError: If configuration validation fails.
        """
        self.config = config
        self._normalize_log_file()

        valid, error = config.validate()
        if not valid:
            raise ValueError(f"Invalid configuration: {error}")

        setup_logging(config.log_level, config.log_file)
        self.logger = logging.getLogger(__name__)
        self.project_lookup: Dict[int, Dict[str, Any]] = {}
        self.logger.info("Scratch Downloader initialized")

    def setup_directories(self) -> bool:
        """Create all required output directories.

        Returns:
            True when all required directories exist after setup.
        """
        success = True
        create_directory(self.config.output_dir)

        for name, path in self.config.get_output_paths().items():
            created = create_directory(path)
            directory_exists = Path(path).is_dir()
            success = success and directory_exists
            status = "created" if created else "exists"
            self.logger.debug("Directory %s %s: %s", name, status, path)

        return success

    def run(self, resume: bool = False) -> Dict[str, Any]:
        """Run the full download workflow.

        Args:
            resume: Whether to skip projects that already have metadata.

        Returns:
            Execution statistics.
        """
        stats: Dict[str, Any] = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "skipped": 0,
            "results": [],
            "failed_ids": [],
            "total_size": 0,
            "output_dir": self.config.output_dir,
        }

        try:
            if not self.setup_directories():
                raise OSError("failed to create one or more output directories")

            paths = self.config.get_output_paths()
            with ScratchAPIClient.from_config(self.config) as api_client:
                with ProjectDownloader(
                    output_dir=paths["projects_dir"],
                    base_url=self.config.project_base_url,
                    timeout=self.config.request_timeout,
                    max_retries=self.config.max_retries,
                ) as downloader:
                    metadata_mgr = MetadataManager(self.config.output_dir)

                    downloaded_ids: List[int] = []
                    if resume:
                        downloaded_ids = metadata_mgr.get_downloaded_ids()
                        self.logger.info(
                            "Found %d already downloaded projects",
                            len(downloaded_ids),
                        )

                    projects = self.fetch_projects(api_client)
                    projects = self.filter_projects_list(projects)
                    self.project_lookup = self._build_project_lookup(projects)

                    if resume and downloaded_ids:
                        downloaded_id_set = set(downloaded_ids)
                        projects = [
                            project
                            for project in projects
                            if project.get("id") not in downloaded_id_set
                        ]
                        self.logger.info(
                            "Remaining projects to download: %d",
                            len(projects),
                        )

                    if not projects:
                        self.logger.warning("No projects to download")
                        metadata_mgr.generate_summary()
                        self.config.save_to_file(
                            str(Path(self.config.output_dir) / "config.json")
                        )
                        self.print_summary(stats)
                        return stats

                    stats = downloader.download_batch(
                        projects,
                        concurrent=self.config.concurrent_downloads,
                        show_progress=True,
                    )
                    metadata_list = self.save_project_metadata(
                        metadata_mgr,
                        api_client,
                        stats["results"],
                    )
                    metadata_mgr.save_batch_index(metadata_list)
                    summary = metadata_mgr.generate_summary()

                    stats["total_size"] = summary.get("total_size", 0)
                    stats["output_dir"] = self.config.output_dir
                    stats["summary"] = summary
                    stats["downloaded_total"] = downloader.get_statistics()
                    self.config.save_to_file(
                        str(Path(self.config.output_dir) / "config.json")
                    )

            self.print_summary(stats)
            return stats
        except Exception as exc:
            self.logger.error("Download workflow failed: %s", exc, exc_info=True)
            stats["error"] = str(exc)
            self.print_summary(stats)
            return stats

    def fetch_projects(self, api_client: ScratchAPIClient) -> List[Dict[str, Any]]:
        """Fetch projects according to the current configuration.

        Args:
            api_client: Scratch API client.

        Returns:
            Project dictionaries fetched from Scratch.
        """
        source = getattr(self.config, "source", "explore")

        if source == "featured":
            self.logger.info("Fetching projects from featured endpoint")
            projects = api_client.get_featured_projects(
                categories=getattr(self.config, "featured_categories", None),
                max_per_category=getattr(self.config, "max_per_category", 40),
            )
        elif source == "users":
            usernames = getattr(self.config, "target_users", [])
            self.logger.info(
                "Fetching projects from %d users: %s",
                len(usernames),
                usernames,
            )
            projects = []
            for username in usernames:
                user_projects = api_client.get_user_projects_batch(
                    username=username,
                    total=self.config.max_projects,
                )
                projects.extend(user_projects)
                self.logger.info(
                    "Fetched %d projects from user %s",
                    len(user_projects),
                    username,
                )
        else:
            projects = api_client.get_projects_batch(
                mode=self.config.filter_mode,
                total=self.config.max_projects,
            )

        if len(projects) > self.config.max_projects:
            projects = projects[: self.config.max_projects]

        self.logger.info(
            "Fetched %d candidate projects (source=%s)",
            len(projects),
            source,
        )
        return projects

    def filter_projects_list(
        self,
        projects: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Filter projects by configured minimum statistics.

        Args:
            projects: Raw project dictionaries.

        Returns:
            Filtered project dictionaries.
        """
        filtered = filter_projects(
            projects,
            min_views=self.config.min_views,
            min_loves=self.config.min_loves,
            min_remixes=self.config.min_remixes,
        )
        self.logger.info(
            "Filtered projects: %d -> %d",
            len(projects),
            len(filtered),
        )
        return filtered

    def save_project_metadata(
        self,
        metadata_mgr: MetadataManager,
        api_client: ScratchAPIClient,
        download_results: List[DownloadResult],
    ) -> List[Dict[str, Any]]:
        """Fetch and save metadata for successful downloads.

        Args:
            metadata_mgr: Metadata manager.
            api_client: Scratch API client.
            download_results: Results returned by the downloader.

        Returns:
            Metadata dictionaries that were saved or prepared for indexing.
        """
        metadata_list: List[Dict[str, Any]] = []

        for result in download_results:
            if not result.success:
                continue

            project_id = result.project_id
            try:
                metadata = api_client.get_project_detail(project_id)
            except Exception as exc:
                self.logger.error(
                    "Failed to fetch project detail for %s: %s",
                    project_id,
                    exc,
                )
                metadata = None

            if metadata is None:
                metadata = dict(self.project_lookup.get(project_id, {}))
                metadata.setdefault("id", project_id)

            download_info = {
                "filepath": result.filepath,
                "file_size": result.file_size,
                "download_time": result.download_time,
                "skipped": result.skipped,
            }
            metadata_for_index = dict(metadata)
            metadata_for_index["project_id"] = project_id
            metadata_for_index["download_info"] = download_info

            if metadata_mgr.save_metadata(project_id, metadata, download_info):
                metadata_list.append(metadata_for_index)

        self.logger.info("Saved metadata for %d projects", len(metadata_list))
        return metadata_list

    def print_summary(self, stats: Dict[str, Any]) -> None:
        """Print a human-readable download summary.

        Args:
            stats: Execution statistics.
        """
        print("\n" + "=" * 50)
        print("Download Summary")
        print("=" * 50)
        print(f"Total projects:           {stats.get('total', 0)}")
        print(f"Successfully downloaded:  {stats.get('success', 0)}")
        print(f"Failed:                   {stats.get('failed', 0)}")
        print(f"Skipped (exists):         {stats.get('skipped', 0)}")
        total_size = format_file_size(stats.get("total_size", 0))
        print(f"Total size:               {total_size}")
        print(f"Output directory:         {self.config.output_dir}")

        if stats.get("failed_ids"):
            print(f"\nFailed project IDs: {stats['failed_ids']}")
        if stats.get("error"):
            print(f"\nError: {stats['error']}")

        print("=" * 50)

    def _normalize_log_file(self) -> None:
        """Ensure relative log filenames are placed under the logs directory."""
        log_path = Path(self.config.log_file)
        if log_path.is_absolute() or log_path.parent != Path("."):
            return

        logs_dir = Path(self.config.output_dir) / "logs"
        self.config.log_file = str(logs_dir / log_path.name)

    def _build_project_lookup(
        self,
        projects: List[Dict[str, Any]],
    ) -> Dict[int, Dict[str, Any]]:
        """Build a project lookup dictionary by project ID.

        Args:
            projects: Project dictionaries.

        Returns:
            Mapping from project ID to project dictionary.
        """
        lookup: Dict[int, Dict[str, Any]] = {}
        for project in projects:
            try:
                project_id = int(project["id"])
            except (KeyError, TypeError, ValueError):
                continue
            lookup[project_id] = project
        return lookup


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments.

    Returns:
        Parsed argparse namespace.
    """
    parser = argparse.ArgumentParser(
        description="Scratch Project Batch Downloader",
        epilog="Example: python main.py -n 50 -m trending --min-views 1000",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-c",
        "--config",
        help="Path to JSON configuration file",
    )
    parser.add_argument(
        "-n",
        "--number",
        type=int,
        default=100,
        help="Number of projects to download (default: 100)",
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=["all", "trending", "popular", "recent"],
        default="trending",
        help="Filter mode (default: trending)",
    )
    parser.add_argument(
        "--source",
        choices=["explore", "featured", "users"],
        default="explore",
        help=(
            "Project source: 'explore' (default, trending/popular/recent), "
            "'featured' (Scratch homepage picks, more stable), "
            "'users' (projects from specific users, most stable)"
        ),
    )
    parser.add_argument(
        "--users",
        nargs="+",
        metavar="USERNAME",
        default=[],
        help=(
            "Scratch usernames to download from (used when --source=users). "
            "Example: --users griffpatch Will_Wam"
        ),
    )
    parser.add_argument(
        "--categories",
        nargs="+",
        metavar="CATEGORY",
        default=None,
        help=(
            "Featured categories to include (used when --source=featured). "
            "Default: all categories. Example: --categories "
            "community_featured_projects community_most_loved_projects"
        ),
    )
    parser.add_argument(
        "-o",
        "--output",
        default="./scratch_projects",
        help="Output directory (default: ./scratch_projects)",
    )
    parser.add_argument(
        "--min-views",
        type=int,
        default=0,
        help="Minimum view count (default: 0)",
    )
    parser.add_argument(
        "--min-loves",
        type=int,
        default=0,
        help="Minimum love count (default: 0)",
    )
    parser.add_argument(
        "--min-remixes",
        type=int,
        default=0,
        help="Minimum remix count (default: 0)",
    )
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=5,
        help="Concurrent downloads (default: 5)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=None,
        help="Read timeout in seconds (default: 60, uses config if not set)",
    )
    parser.add_argument(
        "--connect-timeout",
        type=int,
        default=None,
        help="Connect timeout in seconds (default: 10)",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=None,
        help="Max retry attempts for API requests (default: 5)",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume by skipping projects with existing metadata",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose DEBUG logging",
    )
    return parser.parse_args()


def load_config_from_args(args: argparse.Namespace) -> Config:
    """Load configuration and apply command-line overrides.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Downloader configuration.
    """
    config = Config.load_from_file(args.config) if args.config else Config()

    config.output_dir = args.output
    config.max_projects = args.number
    config.filter_mode = args.mode
    config.source = args.source
    config.concurrent_downloads = args.jobs
    config.min_views = args.min_views
    config.min_loves = args.min_loves
    config.min_remixes = args.min_remixes
    config.log_level = "DEBUG" if args.verbose else args.log_level

    if args.users:
        config.target_users = args.users
    if args.categories is not None:
        config.featured_categories = args.categories

    if args.timeout is not None:
        config.request_timeout = args.timeout
    if args.connect_timeout is not None:
        config.connect_timeout = args.connect_timeout
    if args.retries is not None:
        config.max_retries = args.retries

    return config


def main() -> int:
    """Run the command-line application.

    Returns:
        Process exit code. 0 means success, 1 means failure.
    """
    try:
        print("=" * 50)
        print("Scratch Project Batch Downloader")
        print("=" * 50)
        print()

        args = parse_arguments()
        config = load_config_from_args(args)
        app = ScratchDownloaderApp(config)
        result = app.run(resume=args.resume)

        return 0 if "error" not in result else 1
    except KeyboardInterrupt:
        print("\n\nDownload interrupted by user.")
        return 1
    except Exception as exc:
        print(f"\n\nError: {exc}")
        logging.error("Fatal error: %s", exc, exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())

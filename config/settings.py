"""Central configuration for paths, database, and app metadata."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "hms.db"

APP_TITLE = "Hotel Management System"
APP_VERSION = "0.1.0"


class Settings:
    """Runtime settings used across the application."""

    project_root: Path = PROJECT_ROOT
    data_dir: Path = DATA_DIR
    database_path: Path = DATABASE_PATH
    app_title: str = APP_TITLE
    app_version: str = APP_VERSION

    @classmethod
    def ensure_data_dir(cls) -> None:
        cls.data_dir.mkdir(parents=True, exist_ok=True)

"""Project constants and environment-based settings."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Paths (relative to the repo root)
ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports"

# MOJ spells some region names differently across files; map to one spelling
REGION_MAP = {
    "منطقة مكة المكرمة": "منطقة مكة المكرمه",
    "المنطقة الشرقية": "منطقة الشرقية",
    "منطقة المدينة المنورة": "منطقة المدينة المنوره",
}

# Recognised property classes: residential, commercial, agricultural.
# Rows with any other class are kept but flagged (see ingest.py).
KEPT_CLASSES = ["سكني", "تجاري", "زراعي"]

# Classes in scope for the first baseline model (single-property residential,
# per reports/data-audit-2025-q1.md). Other rows stay in the processed file.
TRAINING_CLASSES = ["سكني"]

# SHA-256 of each audited raw file. Ingestion refuses files that do not match.
RAW_SHA256 = {
    "MOJ-Sales-2024-Q4.csv": "f7a12d5d4708566af287bde6cb0f9b34076da9b72cfcf7d36ec4286c6638c9bd",
    "MOJ-Sales-2025-Q1.csv": "1791ffb992ba7790b8ff541c6adc52b70b1fa5e0bdbe95a480e228e25b0b4f79",
}

# Quarters reserved for the final, frozen evaluation. Baseline code refuses to
# fit or evaluate on them unless explicitly run as the final holdout.
HOLDOUT_PERIODS = ["2025-Q2"]


class Settings(BaseSettings):
    """Read from environment variables or a local .env file (never committed)."""

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: str = "development"
    # No default: the database is not wired up yet, so it stays unset until configured
    database_url: str | None = None


def get_settings() -> Settings:
    return Settings()

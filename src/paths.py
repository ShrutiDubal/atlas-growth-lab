"""Project path helpers."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
MODELS = DATA / "models"
DOCS = ROOT / "docs"
SQL = ROOT / "sql"

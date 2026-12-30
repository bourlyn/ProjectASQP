"""Konfigurasi path dataset dan output untuk proyek ASQP."""

from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
OUTPUT_DIR: Path = BASE_DIR / "outputs"

DATASETS: dict[str, dict[str, Path]] = {
    "rest15": {
        "train": DATA_DIR / "rest15" / "train.txt",
        "dev": DATA_DIR / "rest15" / "dev.txt",
        "test": DATA_DIR / "rest15" / "test.txt",
    },
    "rest16": {
        "train": DATA_DIR / "rest16" / "train.txt",
        "dev": DATA_DIR / "rest16" / "dev.txt",
        "test": DATA_DIR / "rest16" / "test.txt",
    },
}
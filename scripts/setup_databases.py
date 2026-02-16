#!/usr/bin/env python3
"""Initialize data directories and optional Hexacorn database path."""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from src.database.db_manager import DBManager
from src.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    data_dir = project_root / "data"
    (data_dir / "raw" / "scraped-content").mkdir(parents=True, exist_ok=True)
    (data_dir / "raw" / "extension-mentions").mkdir(parents=True, exist_ok=True)
    (data_dir / "processed").mkdir(parents=True, exist_ok=True)
    (data_dir / "reports" / "scan-reports").mkdir(parents=True, exist_ok=True)
    (data_dir / "reports" / "removal-logs").mkdir(parents=True, exist_ok=True)
    (data_dir / "reports" / "chrome-store-reports").mkdir(parents=True, exist_ok=True)
    (data_dir / "hexacorn").mkdir(parents=True, exist_ok=True)
    (data_dir / "cache").mkdir(parents=True, exist_ok=True)
    db = DBManager()
    db.save_json("extension-names.json", [])
    db.save_json("matched-extensions.json", [])
    db.save_json("verified-malicious.json", [])
    logger.info("Data directories and placeholder files created.")
    print("Setup complete. Place Hexacorn CSV at data/hexacorn/extension_mapping.csv if needed.")


if __name__ == "__main__":
    main()

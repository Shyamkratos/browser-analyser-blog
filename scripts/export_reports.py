#!/usr/bin/env python3
"""Export scan reports and verified malicious list to JSON/CSV."""

import json
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from src.database.db_manager import DBManager


def main():
    db = DBManager()
    reports_dir = project_root / "data" / "reports" / "scan-reports"
    out_dir = project_root / "data" / "reports" / "exports"
    out_dir.mkdir(parents=True, exist_ok=True)
    if reports_dir.exists():
        for path in reports_dir.glob("*.json"):
            dest = out_dir / path.name
            dest.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    verified = db.load_verified_malicious()
    out_path = out_dir / "verified-malicious.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump([v.model_dump(mode="json") for v in verified], f, indent=2, default=str)
    print(f"Exported to {out_dir}")


if __name__ == "__main__":
    main()

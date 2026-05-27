"""Run full data pipeline: generate → ETL → train pLTV."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    subprocess.check_call([sys.executable, str(ROOT / "scripts" / "generate_data.py")])
    sys.path.insert(0, str(ROOT))
    from src.etl import run_etl
    from src.pltv import train_pltv

    reports = run_etl()
    for name, r in reports.items():
        print(f"[{'PASS' if r.passed else 'FAIL'}] {name}")

    result = train_pltv()
    print(f"pLTV trained — MAE ${result.mae:.2f}, R² {result.r2:.3f}")
    print("Ready: streamlit run app.py")


if __name__ == "__main__":
    main()

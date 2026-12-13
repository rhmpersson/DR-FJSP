# -*- coding: utf-8 -*-
"""
Functions for file input output
"""

from pathlib import Path
from datetime import datetime
import re
from config import RUNS_DIR
def get_daily_run_path(base_dir=RUNS_DIR, prefix="ga",run_type="", suffix=".txt"):
    """
    Generates a directory with current date to store results in.
    """
    base_dir = Path(base_dir)

    date_str = datetime.now().strftime("%Y-%m-%d")
    date_dir = base_dir / date_str
    date_dir.mkdir(parents=True, exist_ok=True)

    pattern = re.compile(
    rf"^{re.escape(prefix)}_{re.escape(run_type)}_run_(\d+){re.escape(suffix)}$"
)
    existing_runs = []

    for f in date_dir.iterdir():
        if f.is_file():
            m = pattern.match(f.name)
            if m:
                existing_runs.append(int(m.group(1)))

    run_number = max(existing_runs, default=0) + 1
    return date_dir / f"{prefix}_{run_type}_run_{run_number}{suffix}"
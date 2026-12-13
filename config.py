# -*- coding: utf-8 -*-
"""
Configuration file for project directories.

The paths in this file are used to access data for computation and saving 
results aand figures.

The function ensure dirctories creates all directories within the list ALL_VARS
if they do not already exist.
"""

from pathlib import Path

# =========================================================
# Project root
# =========================================================
ROOT = Path(__file__).resolve().parent


# =========================================================
# Data
# =========================================================
DATA_DIR = ROOT / "data"

RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
EXTERNAL_DATA_DIR = DATA_DIR / "external"
BENCHMARK_DATA_DIR = DATA_DIR / "instances_new"
BENCHMARK_DATA_DIR_DUE_DATE = DATA_DIR / "instances_due_dates"
PROD_DATA_DIR = DATA_DIR / "prod_data"
PROD_DATES_DIR = DATA_DIR / "prod_dates"

# Processed dataset variants
PROCESSED_EXTENDED_DIR = PROCESSED_DIR / "extended"
PROCESSED_POOL_DIR = PROCESSED_DIR / "pool_dataset"
PROCESSED_FULL_DIR = PROCESSED_DIR / "full_dataset"
PROCESSED_STANDARD_DIR = PROCESSED_DIR / "standard_dataset"
PROCESSED_STANDARD_WORKER_DIR = PROCESSED_DIR / "standard_worker_dataset"


# =========================================================
# Results
# =========================================================
RESULTS_DIR = ROOT / "results"

RUNS_DIR = RESULTS_DIR / "runs"

# Shared / general
PROFILER_DIR = RESULTS_DIR / "profiler"

# ---- Tuning results ----
TUNING_RESULTS_DIR = RESULTS_DIR / "tuning"
TUNING_RUNS_DIR = TUNING_RESULTS_DIR / "runs"
TUNING_CONVERGENCE_DIR = TUNING_RESULTS_DIR / "convergence"
TUNING_TABLES_DIR = TUNING_RESULTS_DIR / "tables"
TUNING_FIGURES_DIR = TUNING_RESULTS_DIR / "figures"
TUNING_CONFIGS_DIR = TUNING_RESULTS_DIR / "configs"
TUNING_SUMMARIES_DIR = TUNING_RESULTS_DIR / "summaries"

# ---- Final optimization results ----
OPT_RESULTS_DIR = RESULTS_DIR / "optimization"
OPT_RUNS_DIR = OPT_RESULTS_DIR / "runs"
OPT_SCHEDULES_DIR = OPT_RESULTS_DIR / "schedules"
OPT_TABLES_DIR = OPT_RESULTS_DIR / "tables"
OPT_FIGURES_DIR = OPT_RESULTS_DIR / "figures"
OPT_CONFIGS_DIR = OPT_RESULTS_DIR / "configs"
OPT_SUMMARIES_DIR = OPT_RESULTS_DIR / "summaries"
OPT_BENCHMARK_DIR = OPT_RESULTS_DIR / "benchmark"
OPT_RESULTS_SOLVERS = OPT_RESULTS_DIR / "solvers"


OPT_BENCHMARK_RESULTS_DIR = OPT_RESULTS_SOLVERS / "benchmark_results"

# =========================================================
# Optional helper collections
# =========================================================

ALL_DIRS = [
    # Data
    DATA_DIR,
    RAW_DIR,
    INTERIM_DIR,
    PROCESSED_DIR,
    EXTERNAL_DATA_DIR,
    BENCHMARK_DATA_DIR,
    BENCHMARK_DATA_DIR_DUE_DATE,
    PROD_DATA_DIR,
    DATA_DIR/"instances"/"benchmark_instances", #Hard coded in solver
    DATA_DIR / "prod_dates",
    

    # Processed dataset variants
    PROCESSED_EXTENDED_DIR,
    PROCESSED_POOL_DIR,
    PROCESSED_FULL_DIR,
    PROCESSED_STANDARD_DIR,
    PROCESSED_STANDARD_WORKER_DIR,

    # General results
    RESULTS_DIR,
    RUNS_DIR,
    PROFILER_DIR,

    # Tuning results
    TUNING_RESULTS_DIR,
    TUNING_RUNS_DIR,
    TUNING_CONVERGENCE_DIR,
    TUNING_TABLES_DIR,
    TUNING_FIGURES_DIR,
    TUNING_CONFIGS_DIR,
    TUNING_SUMMARIES_DIR,

    # Optimization results
    OPT_RESULTS_DIR,
    OPT_RUNS_DIR,
    OPT_SCHEDULES_DIR,
    OPT_TABLES_DIR,
    OPT_FIGURES_DIR,
    OPT_CONFIGS_DIR,
    OPT_SUMMARIES_DIR,
    OPT_BENCHMARK_DIR,
    OPT_RESULTS_SOLVERS,
    OPT_BENCHMARK_RESULTS_DIR,
    ROOT / OPT_RESULTS_DIR / "solvers"/"benchmark_results"
]



def ensure_directories() -> None:
    """Create all configured directories if they do not already exist."""
    for path in ALL_DIRS:
        path.mkdir(parents=True, exist_ok=True)
        
if __name__ == "__main__":
    ensure_directories()
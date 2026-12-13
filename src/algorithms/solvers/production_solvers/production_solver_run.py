import json
import os
import time
import re

from src.algorithms.solvers.production_solvers.heuristic import heuristic_solver
from src.algorithms.solvers.production_solvers.Z3 import DRFJSP_Z3
from src.algorithms.solvers.production_solvers.GUROBI import DRFJSP_GUROBI
from src.algorithms.solvers.production_solvers.ORTOOLS import DRFJSP_ORTOOLS
from config import DATA_DIR, OPT_RESULTS_SOLVERS


def natural_sort_key(filename):
    return [int(c) if c.isdigit() else c for c in re.split(r'(\d+)', filename)]


directory       = os.path.abspath(f"{DATA_DIR}/instances/prod_instances")
dates_directory = os.path.abspath(f"{DATA_DIR}/instances/prod_instances_dates")

files = sorted(os.listdir(directory), key=natural_sort_key)
SOLVERS = {
    "ortools": DRFJSP_ORTOOLS
    #"heuristic": heuristic_solver,
}

STATUSES = {"sat", "OPTIMAL", "FEASIBLE"}


def run_solver(solver, files, output_file, dates_dir):
    results = []
    start = time.time()

    for filename in files:
        instance_path = os.path.join(directory, filename)
        dates_filename = filename.replace("_indexed", "_due_dates")
        dates_path = os.path.join(dates_directory, dates_filename)

        print(f"[{time.strftime('%H:%M:%S')}] Running instance: {filename}")

        res = solver(instance_path, dates_path)

        if res == "Model INFEASIBLE":
            row = {"instance": filename, "status": "INFEASIBLE"}
        else:
            row = res
            row["tardy_jobs"]  = {str(k): v for k, v in res["tardy_jobs"].items()}
            row["completions"] = {str(k): v for k, v in res["completions"].items()}

        print(f" Status: {row.get('status')} | makespan={row.get('makespan')} | "
              f"tardy={row.get('num_tardy')} | t={row.get('solve_time', 0):.2f}s")

        results.append(row)

        with open(output_file, "w") as f:
            json.dump(results, f, indent=3)

    end = time.time()
    print(f"Finished {len(files)} in {round(end - start, 2)}s --> {output_file}\n")

for flag, solver_fn in SOLVERS.items():
    print(f"=== Running {flag.upper()} ===")

    run_solver(solver_fn, files, f"{OPT_RESULTS_SOLVERS}/prod_data_tard_{flag}.json", dates_directory)


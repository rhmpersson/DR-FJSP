import json
import os
import time
import re

from src.algorithms.solvers.benchmark_solvers.heuristic import heuristic_solver
from src.algorithms.solvers.benchmark_solvers.Z3 import DRFJSP_Z3
from src.algorithms.solvers.benchmark_solvers.GUROBI import DRFJSP_GUROBI
from src.algorithms.solvers.benchmark_solvers.ORTOOLS import DRFJSP_ORTOOLS
from config import DATA_DIR,OPT_RESULTS_DIR
def natural_sort_key(filename):
    name = os.fsdecode(filename)
    return [int(c) if c.isdigit() else c for c in re.split(r'(\d+)', name)]

directory = os.fsencode(f"{DATA_DIR}/instances/benchmark_instances")
files = sorted(os.listdir(directory), key=natural_sort_key)

SOLVERS = {
"z3": DRFJSP_Z3,
"gurobi": DRFJSP_GUROBI,
"ortools": DRFJSP_ORTOOLS
}


#
#"heuristic": heuristic_solver,
#
#
#
STATUSES = {"sat", "OPTIMAL", "FEASIBLE"}


def run_solver(solver, files, output_file):
    results = []
    start = time.time()

    for file in files:
        filename = os.fsdecode(file)
        print(f"[{time.strftime('%H:%M:%S')}] Running instance: {filename}")
        res, makespan, solve_time = solver(os.path.join(directory, file))
        res = str(res)

        print(f" Result: {res} | makespan={makespan} | t={f'{solve_time:.2f}s' if solve_time is not None else 'N/A'}")

        results.append({
            "Instance": filename,
            "Result": res,
            "Makespan": int(str(makespan)) if res in STATUSES else None,
            "Solve_time": solve_time
        })

        with open(output_file, "w") as f:
            json.dump(results, f, indent=3)

    end = time.time()
    print(f'Finished {len(files)} in {round(end - start, 2)}s --> {output_file}\n')


for flag, solver_fn in SOLVERS.items():
    print(f"=== Running {flag.upper()} ===")
    run_solver(solver_fn, files, f"{OPT_RESULTS_DIR}/solvers/benchmark_results/{flag}.json")

# -*- coding: utf-8 -*-
"""
Running repeated runs of the greedy heuristic algorithm
Saving data continously and restarts after latest saved file if interupted. 
"""



import json
import os
import re
import csv
import statistics
import time
from pathlib import Path
from src.algorithms.GA.core.ga_setup import DRFJSP_Problem
from src.algorithms.heuristics.baseline import run_greedy_benchmark, forward_scheduler_chromosome
from config import BENCHMARK_DATA_DIR, OPT_BENCHMARK_DIR,BENCHMARK_DATA_DIR_DUE_DATE,PROD_DATA_DIR
import pandas as pd
import numpy as np
import random

# CONFIG
NUMBER_OF_RUNS = 1

#Datasets have different formats on due dates and needs different handling.
DATASET_TYPE = "BM" #BM, prod_BM
DATA_DIR = BENCHMARK_DATA_DIR

OUT_FLAT_JSON = OPT_BENCHMARK_DIR / "SPTgreedy_prod_runs_flat_rand_test.json"
OUT_FLAT_CSV = OPT_BENCHMARK_DIR / "SPTgreedy_prod_runs_flat_rand_test.csv"
OUT_SUMMARY_JSON = OPT_BENCHMARK_DIR / "SPTgreedy_prod_summary_by_instance_rand_test.json"


def natural_sort_key(filename):
    name = os.fsdecode(filename)
    return [int(c) if c.isdigit() else c for c in re.split(r"(\d+)", name)]


def load_existing_runs(path):
    if not path.exists():
        return []

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json_atomic(data, path):
    tmp_path = path.with_suffix(path.suffix + ".tmp")

    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=3)

    tmp_path.replace(path)


def save_csv(data, path):
    if not data:
        return

    fieldnames = list(data[0].keys())

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)


def summarize_by_instance(records):
    summary = []

    instances = sorted(
        {r["Instance"] for r in records},
        key=natural_sort_key
    )

    for instance in instances:
        rows = [
            r for r in records
            if r["Instance"] == instance and r["Makespan"] is not None
        ]

        if not rows:
            summary.append({
                "Instance": instance,
                "n_runs": 0,
                "mean_makespan": None,
                "min_makespan": None,
                "max_makespan": None,
                "std_makespan": None,
                "mean_solve_time": None,
                "min_solve_time": None,
                "max_solve_time": None,
            })
            continue

        makespans = [r["Makespan"] for r in rows]
        solve_times = [r["Solve_time"] for r in rows]

        summary.append({
            "Instance": instance,
            "n_runs": len(rows),
            "mean_makespan": statistics.mean(makespans),
            "min_makespan": min(makespans),
            "max_makespan": max(makespans),
            "std_makespan": statistics.stdev(makespans) if len(makespans) > 1 else None,
            "mean_solve_time": statistics.mean(solve_times),
            "min_solve_time": min(solve_times),
            "max_solve_time": max(solve_times),
        })

    return summary


def run_solver(solver, files,data_dir = DATA_DIR, dataset_type=DATASET_TYPE):
    records = load_existing_runs(OUT_FLAT_JSON)

    completed = {
        (r["Instance"], r["Run"])
        for r in records
    }

    start_time = time.time()

    for seed_nr, file in enumerate(files, start=1):
        filename = os.fsdecode(file)
        if dataset_type == "BM":
            base = BENCHMARK_DATA_DIR_DUE_DATE
            path=BENCHMARK_DATA_DIR
            name = Path(filename).with_suffix("").name + "_due_date.csv"
            filename_prop = base / name
            due_dates = pd.read_csv(
                filename_prop,
                sep=";",                   
                parse_dates=["Due date", "Created date", "Start date", "End date"]
            )
            scheduling_problem = DRFJSP_Problem(BENCHMARK_DATA_DIR / filename, dataset_type='BM', objective_mode='makespan')
            scheduling_problem.set_due_dates(due_dates)
            scheduling_problem.due_times=scheduling_problem.due_dates["End date"].astype(int).tolist()
            scheduling_problem.forward_schedule,_ = forward_scheduler_chromosome(scheduling_problem, scheduling_problem.due_dates)
            scheduling_problem.set_baseline()
        elif dataset_type == "prod_BM":
            base = PROD_DATA_DIR
            path=PROD_DATA_DIR
            name = Path(filename).with_suffix("").name + "_due_date.txt"
            base_name = os.path.splitext(os.path.basename(os.fsdecode(filename)))[0].removesuffix("_indexed")
            filename_prop = base_name + "_due_dates.txt"
            due_dates = pd.read_csv(
                PROD_DATA_DIR / filename_prop,
                sep=";",                    # important if semicolon separated
                parse_dates=["Due date", "Created date", "Start date", "End date"]
            )
            
        scheduling_problem = DRFJSP_Problem(path / filename, dataset_type='prod_BM', objective_mode='makespan')
        scheduling_problem.set_due_dates(due_dates)
        if dataset_type != "BM":
            scheduling_problem.get_due_time()
        #EXPERIMENTING with due times
        # scheduling_problem.due_times = (np.array(scheduling_problem.due_times) * 0.3).astype(int).tolist()
        # scheduling_problem.due_times = [35,55,70,275,105,450,115,110,165,230]
        # scheduling_problem.due_times = random.sample(range(60,960),scheduling_problem.number_of_jobs)
        for run in range(1, NUMBER_OF_RUNS + 1):
            key = (filename, run)

            if key in completed:
                print(f"Skipping existing: {filename}, run {run}")
                continue

            print(f"\nRunning {filename}, run {run}/{NUMBER_OF_RUNS}")

            run_start = time.time()

            try:
                res, metrics, solve_time = solver(scheduling_problem, scheduling_problem.due_dates)
                makespan = metrics["makespan"]
                tardiness = metrics["tardiness"]
                nr_tardy_jobs = metrics["nr_tardy_jobs"]
                lateness = metrics["lateness"]
                c_sum = metrics["c_sum"]
                record = {
                    "Run": run,
                    "Instance": filename,
                    "Result": str(res),
                    "Makespan": makespan if str(res) == "sat" else None,
                    "Tardiness": tardiness if str(res) == "sat" else None,
                    "Nr tardy jobs": nr_tardy_jobs if str(res) == "sat" else None,
                    "Lateness": lateness if str(res) == "sat" else None,
                    "c_sum": c_sum if str(res) == "sat" else None,
                    "Solve_time": solve_time,
                    "Wall_time_outer": time.time() - run_start,
                    "Seed":seed_nr,
                    "Due times": scheduling_problem.due_times,
                    "Error": None,
                }

            except Exception as e:
                record = {
                    "Run": run,
                    "Instance": filename,
                    "Result": "ERROR",
                    "Makespan": None,
                    "Solve_time": None,
                    "Wall_time_outer": time.time() - run_start,
                    "Error": repr(e),
                }

                print(f"ERROR on {filename}, run {run}: {e}")

            records.append(record)
            completed.add(key)

            # Continuous durable save after every single run
            save_json_atomic(records, OUT_FLAT_JSON)
            save_csv(records, OUT_FLAT_CSV)

            summary = summarize_by_instance(records)
            save_json_atomic(summary, OUT_SUMMARY_JSON)

            print(
                f"{filename} run {run}: "
                f"{record['Result']} | "
                f"makespan={record['Makespan']} | "
                f"solve_time={record['Solve_time']}"
            )

    total_time = time.time() - start_time
    print(f"\nFinished benchmark in {total_time:.2f}s")
    print(f"Saved flat JSON: {OUT_FLAT_JSON}")
    print(f"Saved flat CSV: {OUT_FLAT_CSV}")
    print(f"Saved summary JSON: {OUT_SUMMARY_JSON}")


if DATASET_TYPE == "BM":
    files = sorted(os.listdir(os.fsencode(BENCHMARK_DATA_DIR)), key=natural_sort_key)
elif DATASET_TYPE == "prod_BM":
    files = [
         f for f in os.listdir(os.fsencode(PROD_DATA_DIR))
         if os.fsdecode(f).endswith("_indexed.txt")
     ]
    files = sorted(files, key=natural_sort_key)

print("=== Running Greedy benchmark ===")

run_solver(run_greedy_benchmark, files)


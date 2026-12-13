# -*- coding: utf-8 -*-
"""
Runs a parameter search for the GA.

Stores results for investigating convergence.
"""
import pandas as pd
import json

from itertools import product
from pathlib import Path
from src.algorithms.GA.experiments.experiment_runner import run_parameter_search
from src.algorithms.GA.utils.utils import file_list
import string
from config import  TUNING_RUNS_DIR, TUNING_SUMMARIES_DIR
from config import  RUNS_DIR
from datetime import datetime
import re
from src.algorithms.GA.monitoring.termination import TimeOrNoImprovementTermination

def save_experiment_config(run_dir, config_dict):
    filename = run_dir / "experiment_config.json"
    with open(filename, "w") as f:
        json.dump(config_dict, f, indent=2)

def make_experiment_dir(base_dir=RUNS_DIR, prefix="ga", run_type=None):
    base_dir = Path(base_dir)

    date_str = datetime.now().strftime("%Y-%m-%d")
    date_dir = base_dir / date_str
    date_dir.mkdir(parents=True, exist_ok=True)

    if run_type:
        pattern = re.compile(
            rf"^{re.escape(prefix)}_{re.escape(run_type)}_run_(\d+)$"
        )
        name_template = f"{prefix}_{run_type}_run_{{}}"
    else:
        pattern = re.compile(
            rf"^{re.escape(prefix)}_run_(\d+)$"
        )
        name_template = f"{prefix}_run_{{}}"

    existing_runs = []

    for f in date_dir.iterdir():
        if f.is_dir():
            m = pattern.match(f.name)
            if m:
                existing_runs.append(int(m.group(1)))

    run_number = max(existing_runs, default=0) + 1
    experiment_dir = date_dir / name_template.format(run_number)
    experiment_dir.mkdir(parents=True, exist_ok=False)
    (experiment_dir / "figures").mkdir()
    (experiment_dir / "logs").mkdir()
    (experiment_dir / "configs").mkdir()

    return experiment_dir

def set_parameters():
    # Dataset
    dataset_type = 'BM'
    # Get paths to filename
    instance_labels = list(string.ascii_uppercase)
    list_of_files = [
            "BM1286_001.txt",
            "BM1286_002.txt",
            "BM1286_003.txt",
            "BM1286_004.txt",
            "BM1286_005.txt"
            
            ]
    instances  = file_list(dataset_type, list_of_files)
    
    # Parameters
    # Fast search found that pressure 2 was best out of 2,4,8
    experiment_name = "Mutation_config_1_seed_no_mac_wac_crossover"
    param_grid = {
        "pop_size": [10],
        "pressure": [6],
        "cx_prob" : [0.2],
        # "mut_prob": [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1],
        # "osc_prob": [0.3],
        # "mac_prob": [0.3],
        # "wac_prob": [0.3],
        "seed": [1,2,3,4,5],
    }
    mutation_configs = [
    {"mut_prob": 1.0, "osc_prob": 0.4, "mac_prob": 0.4, "wac_prob": 0.3},
    {"mut_prob": 1.0, "osc_prob": 0.3, "mac_prob": 0.2, "wac_prob": 0.7},
    {"mut_prob": 1.0, "osc_prob": 0.6, "mac_prob": 0.6, "wac_prob": 0.6},
    {"mut_prob": 0.8, "osc_prob": 0.7, "mac_prob": 0.3, "wac_prob": 0.2},
    {"mut_prob": 0.6, "osc_prob": 0.3, "mac_prob": 0.6, "wac_prob": 0.5},
    {"mut_prob": 0.5, "osc_prob": 0.3, "mac_prob": 0.7, "wac_prob": 0.2},
    {"mut_prob": 0.8, "osc_prob": 0.3, "mac_prob": 0.2, "wac_prob": 0.7},
    {"mut_prob": 0.8, "osc_prob": 0.2, "mac_prob": 0.2, "wac_prob": 0.2},
    {"mut_prob": 0.8, "osc_prob": 0.6, "mac_prob": 0.6, "wac_prob": 0.6},

]
    # Objectives
    objective_modes = [ 
        # "makespan",
        # "completion_sum",
        # "tardiness",
        "lateness",
        ]

    EVALUATION_BUDGET = 10000


    base_param_list = [
        dict(zip(param_grid.keys(), v))
        for v in product(*param_grid.values())
    ]
    param_list = []

    for base in base_param_list:
        for mut_cfg in mutation_configs:
            combined = base.copy()
            combined.update(mut_cfg)
            param_list.append(combined)
        
    return instances,instance_labels,dataset_type, param_list,param_grid,experiment_name, objective_modes, EVALUATION_BUDGET


def main():
    seed_pop = True
    mac_wac_crossover = False
    prop_seed = False
    (instances,
     instance_labels,
     dataset_type,
     param_list,  
     param_grid,
     experiment_name,
     objective_modes, 
     EVALUATION_BUDGET
     ) = set_parameters()
    objective_mode = "lateness"
    config_dict = {
        "experiment_name": experiment_name,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "dataset_type": dataset_type,
        "instances": [
            {"label": label, "name": Path(f_indexed).stem}
            for label, (f_indexed, _, _ ) in zip(instance_labels, instances)
        ],
        "seed_population": seed_pop,
        "mac_wac_crossover":mac_wac_crossover,
        "Proportional seed": prop_seed,
        "param_grid": param_grid,
        "objective_modes": objective_modes,
        "evaluation_budget": EVALUATION_BUDGET,
        "run_generation": {
            "method": "cartesian_product",
            "n_param_combinations": len(param_list),
            "n_instances": len(instances),
            "n_objectives": len(objective_modes),
            "total_runs_planned": len(param_list) * len(instances) ,
        },
        "analysis_defaults": {
            "primary_metric": "best_f",
            "group_cols": ["objective_mode", "pop_size", "pressure", "cx_prob", "mut_prob"],
        },
        "notes": ""
    }
    # Store data
    results = []
    history = []

    # Loop over all parameters, seeds and instances.
    global_run_id = 0
    for instance_idx,(filename_indexed, filename_named, filename_prop) in enumerate(instances):
        instance_path = Path(filename_indexed)
        instance_name = instance_path.stem
        instance_label = instance_labels[instance_idx]
    
        print(f"\n=== Instance {instance_idx + 1}/{len(instances)}: {instance_name} ===")
        for run, params in enumerate(param_list):
            run_params = params.copy()
            run_params["experiment"] = experiment_name
            run_params["evaluation_budget"] = EVALUATION_BUDGET
            run_params["objective_mode"] = objective_mode
           
            n_gen = EVALUATION_BUDGET // run_params["pop_size"]
            
            termination = TimeOrNoImprovementTermination(
                max_seconds=3600,     # timeout
                max_gen=n_gen,       # fallback cap,generations
                patience=n_gen,        # stop after  gens without improvement
                min_delta=1,       # improvement must be at least min_delta fitness unit
                debug=False
            )
            
            print(f"Parameter run {run}/{len(param_list)}")
            res, his, log_json  = run_parameter_search(
                    filename_indexed=filename_indexed,
                    filename_prop=filename_prop,
                    dataset_type=dataset_type,
                    params=run_params,
                    runs_dir=TUNING_RUNS_DIR,
                    #n_gen=n_gen,
                    termination=termination,
                    objective_mode = objective_mode,
                    printing = False,
                    seed_pop=seed_pop,
                    mac_wac_crossover=mac_wac_crossover,
                    prop_seed=prop_seed
                    )
            
            result_row = {
                        "global_run_id": global_run_id,
                        "experiment": experiment_name,
                        "instance": instance_name,
                        "instance_label": instance_label,
                        "dataset_type": dataset_type,
                        "seed": run_params["seed"],
                        "objective_mode": objective_mode,
                        "evaluation_budget": EVALUATION_BUDGET,
                        "n_gen": n_gen,
                        "pop_size": run_params["pop_size"],
                        "pressure": run_params["pressure"],
                        "cx_prob": run_params["cx_prob"],
                        "mut_prob": run_params["mut_prob"],
                        "osc_prob": run_params["osc_prob"],
                        "mac_prob": run_params["mac_prob"],
                        "wac_prob": run_params["wac_prob"],
                        "best_f": res["best_f"],
                        "runtime_sec": res["runtime_sec"],
                    }
            
            results.append(result_row)
          
          
            his_df = pd.DataFrame(his)
            his_df["global_run_id"] = global_run_id
            his_df["experiment"] = experiment_name
            his_df["instance"] = instance_name
            his_df["instance_label"] = instance_label
            his_df["dataset_type"] = dataset_type
            his_df["seed"] = run_params["seed"]
            his_df["objective_mode"] = objective_mode
            his_df["evaluation_budget"] = EVALUATION_BUDGET
            his_df["n_gen"] = n_gen
            his_df["pop_size"] = run_params["pop_size"]
            his_df["pressure"] = run_params["pressure"]
            his_df["cx_prob"] = run_params["cx_prob"]
            his_df["mut_prob"] = run_params["mut_prob"]
            his_df["osc_prob"] = run_params["osc_prob"]
            his_df["mac_prob"] = run_params["mac_prob"]
            his_df["wac_prob"] = run_params["wac_prob"]
          
            history.append(his_df)

            global_run_id+=1
        
        df_res = pd.DataFrame(results)
        df_his = pd.concat(history,ignore_index=True)



# Save all data
    experiment_dir = make_experiment_dir(
    base_dir=TUNING_SUMMARIES_DIR,
    prefix="ga",
    run_type=experiment_name,
)
    save_experiment_config(experiment_dir, config_dict)

    df_his.to_csv(experiment_dir / "history.csv", index=False)
    df_his.to_parquet(experiment_dir / "history.parquet", index=False)
    df_res.to_csv(experiment_dir / "results.csv", index=False)
    df_res.to_parquet(experiment_dir / "results.parquet", index=False)
    with open(experiment_dir / "run_log.json", "w") as f:
        json.dump(log_json, f, indent=2)
        
if __name__ == "__main__":
    main()

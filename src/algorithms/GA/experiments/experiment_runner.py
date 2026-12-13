# -*- coding: utf-8 -*-
"""
Contains functions to run GA aand return relvant results.
"""
import numpy as np
import pandas as pd
import json
import random
from pathlib import Path
from src.algorithms.GA.core.ga_setup import drfjsp_algorithm
from src.algorithms.GA.monitoring.termination import TimeOrNoImprovementTermination
import os
from pymoo.optimize import minimize
from src.algorithms.GA.io.run_io import get_daily_run_path
from time import perf_counter
import time
from config import OPT_RESULTS_DIR
from src.algorithms.GA.utils.utils import file_list
from src.algorithms.GA.decoding.decoder_full import  decode_full
from src.algorithms.GA.decoding.decoder_simple import  decode_simple

def run_ga_random_seed(algorithm,
                          scheduling_problem,
                          crossover,
                          mutation,
                          callback,
                          params,
                          runs_dir,
                          termination,
                          number_of_generations = 100, 
                          random_seed = -1,
                          ):
        """
        Run function for calling the GA one time
        """
        crossover.reset_stats()
        mutation.reset_stats()
        callback.data = {k: [] for k in callback.data}
        if random_seed == -1 :
            random_seed = np.random.randint(0, 10_000_000)
        print(f"Running with seed: {random_seed}")
        np.random.seed(random_seed)
        
        t0 = perf_counter()
        cpu_t0 = time.process_time()
        res = minimize(
            scheduling_problem,
            algorithm,
            verbose=False,
            callback=callback,
            copy_algorithm=False,
            termination=termination
        )
        cpu_runtime = time.process_time() - cpu_t0
        runtime = perf_counter() - t0
        print(f"Runtime: {runtime}")
        print(f"Cpu runtime: {cpu_runtime}")
        
        
        best_f = float(res.F[0] if hasattr(res.F, "__len__") else res.F)
        log_json = {
            
            "meta" : {
            "experiment": params.get("experiment"),
            "instance": str(params.get("instance")),
            },
        
            "params" :{
            "pop_size": params.get("pop_size"),
            "pressure": params.get("pressure"),
            "cx_prob": params.get("cx_prob"),
            "mut_prob": params.get("mut_prob"),
            "osc_prob": params.get("osc_prob"),
            "mac_prob": params.get("mac_prob"),
            "wac_prob": params.get("wac_prob"),
            },
            
            "run_config": {
            "seed": random_seed,
            "objective_mode": params.get("objective_mode"),
            "evaluation_budget": params.get("evaluation_budget"),
            "n_gen": number_of_generations,
            },
            
            "results" :{
            "best_f": best_f,
            "best_makespan": callback.data["best_makespan"][-1],
            "best_completion_sum": callback.data["best_completion_sum"][-1],
            "best_tardiness": callback.data["best_tardiness"][-1] ,
            "best_nr_tardy_jobs": callback.data["best_nr_tardy_jobs"][-1] ,
            "best_lateness": callback.data["best_nr_tardy_jobs"][-1] ,
            "best_makespan_rpd": callback.data["best_makespan_rpd"][-1] ,
            "best_completion_sum_rpd":callback.data["best_completion_sum_rpd"][-1],
            "best_tardiness_rpd":callback.data["best_tardiness_rpd"][-1] ,
            "best_nr_tardy_jobs_rpd": callback.data["best_nr_tardy_jobs_rpd"][-1] ,
            "best_lateness_diff": callback.data["best_lateness_diff"][-1] ,
            "n_eval": res.algorithm.evaluator.n_eval,
            "runtime": runtime,

            }, 
        }
        
        log_df = pd.DataFrame(callback.data)
        filename = get_daily_run_path(base_dir=runs_dir,suffix=".csv")
        print(f"Logging runs path: {filename}")
        log_df.to_csv(filename, index=False)
        filename = get_daily_run_path(base_dir=runs_dir,suffix=".parquet")
        log_df.to_parquet(filename, index=False)
        
        filename = get_daily_run_path(base_dir=runs_dir,suffix=".json")
        print(f"Logging json path: {filename}")
        with open(filename, "w") as f:
            json.dump(log_json, f, indent=2)
        
        return res
    
def run_parameter_search(filename_indexed,
                         filename_prop,
                          dataset_type, 
                          params,
                          runs_dir,
                          termination,
                          random_seed=False,
                          n_gen = 0,
                          objective_mode ="makespan",
                          printing=False,
                          seed_pop=True,
                          mac_wac_crossover=True,
                          prop_seed = True
                         ):
    """
    Calls the GA returning logging data for investigating parameter effects and 
    and effect of chromosome repairs
    """
    
    scheduling_problem, algorithm, crossover, mutation, callback = drfjsp_algorithm(
        filename_indexed,
        filename_prop,
        dataset_type,
        pop_size=params["pop_size"],
        pressure=params["pressure"],
        cx_prob = params["cx_prob"],
        mut_prob=params["mut_prob"],
        osc_prob=params.get("osc_prob", 0.3),
        mac_prob=params.get("mac_prob", 0.3),
        wac_prob=params.get("wac_prob", 0.3),
        objective_mode=objective_mode,
        printing=printing,
        seed=seed_pop,
        mac_wac_crossover=mac_wac_crossover,
        prop_seed = prop_seed
    )
    

    

    #Run experiment 
    t0 = perf_counter()
    res = run_ga_random_seed(
        algorithm,
        scheduling_problem,
        crossover,
        mutation,
        callback,
        params=params,
        runs_dir=runs_dir,
        termination=termination,
        number_of_generations = n_gen,
        random_seed = params["seed"]
    )
    runtime = perf_counter() - t0
    
    result = {
        "instance": filename_indexed,
        **params,
        "best_f": float(res.F[0] if hasattr(res.F, "__len__") else res.F),
        "runtime_sec": runtime,
        "cx_repairs_total": getattr(crossover, "total_repairs", None),
        "mut_repairs_total": getattr(mutation, "total_repairs", None),
        }

    history = callback.data
       
    log_json = {
        "meta" : {
        "experiment": params.get("experiment"),
        "instance": str(params.get("instance")),
        },
    
        "params" :{
        "pop_size": params.get("pop_size"),
        "pressure": params.get("pressure"),
        "cx_prob": params.get("cx_prob"),
        "mut_prob": params.get("mut_prob"),
        "osc_prob": params.get("osc_prob"),
        "mac_prob": params.get("mac_prob"),
        "wac_prob": params.get("wac_prob"),
        },
        
        "run_config": {
        "seed": random_seed,
        "objective_mode": params.get("objective_mode"),
        "evaluation_budget": params.get("evaluation_budget"),
        "n_gen": n_gen,
        },
        
        "results" : {
        "best_f": float(res.F[0] if hasattr(res.F, "__len__") else res.F),
        "best_makespan": callback.data["best_makespan"][-1],
        "best_completion_sum": callback.data["best_completion_sum"][-1],
        "best_tardiness": callback.data["best_tardiness"][-1] ,
        "best_nr_tardy_jobs": callback.data["best_nr_tardy_jobs"][-1] ,
        "best_makespan_rpd": callback.data["best_makespan_rpd"][-1] ,
        "best_completion_sum_rpd":callback.data["best_completion_sum_rpd"][-1],
        "best_tardiness_rpd":callback.data["best_tardiness_rpd"][-1] ,
        "best_nr_tardy_jobs_rpd": callback.data["best_nr_tardy_jobs_rpd"][-1] ,
        "n_eval": res.algorithm.evaluator.n_eval,
        "runtime": runtime,
        },
        }

        
            
    return result, history, log_json





def decode_solution(problem, dataset_type, sequence, machine, worker):
    if dataset_type == "standard_worker":
        return decode_simple(problem, sequence, machine, worker)
    elif dataset_type == "full" or dataset_type == 'BM':
        return decode_full(problem, sequence, machine, worker)
    else:
        raise ValueError(f"Unknown dataset_type: {dataset_type}")


def run_ga_benchmark(filename_BM, seed_nr=None):
    """ 
    Calls GA for comparision with solvers on benchmark and production data.
    """
    dataset_type='BM'
    runs_dir=OPT_RESULTS_DIR
    seed_pop=True
    mac_wac_crossover=False
    prop_seed=False
    n_gen = 1000
    termination = TimeOrNoImprovementTermination(
        max_seconds=3600,    
        max_gen=None,       
        patience=500,        # stop after N gens without improvement
        min_delta=1.0,       # improvement must be at least 1 fitness unit
        debug=False
    )
    objective_mode ="makespan"
    printing=False
    params = {
        "pop_size": 10,
        "pressure": 4,
        "cx_prob" : 0.2,
        "mut_prob": 0.8,
        "osc_prob": 0.2,
        "mac_prob": 0.2,
        "wac_prob": 0.2,
        "seed": -1,
        "objective_mode":"makespan",
        "experiment" : "BM data",
    }
    base_name = os.path.splitext(os.path.basename(os.fsdecode(filename_BM)))[0].removesuffix("_indexed")
    list_of_files = [base_name]
    instances  = file_list(dataset_type, list_of_files)
    _,_,filename_prop=instances[0]
    filename_BM = Path(filename_BM.decode())
    scheduling_problem, algorithm, crossover, mutation, callback = drfjsp_algorithm(
        filename_BM,
        filename_prop=filename_prop,
        dataset_type=dataset_type,
        pop_size=params["pop_size"],
        pressure=params["pressure"],
        cx_prob = params["cx_prob"],
        mut_prob=params["mut_prob"],
        osc_prob=params.get("osc_prob", 0.3),
        mac_prob=params.get("mac_prob", 0.3),
        wac_prob=params.get("wac_prob", 0.3),
        objective_mode=objective_mode,
        printing=printing,
        mac_wac_crossover=mac_wac_crossover,
        seed = seed_pop,
        prop_seed = prop_seed
    )
    if seed_nr is not None:
        random.seed(seed_nr)
        scheduling_problem.due_times = random.sample(range(60,960),scheduling_problem.number_of_jobs)
    # Run experiment 
    t0 = perf_counter()
    res = run_ga_random_seed(
        algorithm,
        scheduling_problem,
        crossover,
        mutation,
        callback,
        params=params,
        runs_dir=runs_dir,
        number_of_generations = n_gen,
        random_seed = params["seed"],
        termination=termination
    )
    runtime = perf_counter() - t0 
    
    
    makespan = callback.data["best_makespan"][-1]
    tardiness = callback.data["best_tardiness"][-1]
    nr_tardy_jobs = callback.data["best_nr_tardy_jobs"][-1]
    lateness = callback.data["best_lateness"][-1]
    c_sum = callback.data["best_completion_sum"][-1]
    metrics = {
        "makespan": int(makespan),
        "tardiness": int(tardiness),
        "nr_tardy_jobs": int(nr_tardy_jobs),
        "lateness": int(lateness),
        "c_sum" : int(c_sum)
        }
    
    due_times = scheduling_problem.due_times
    return 'sat', metrics, runtime,due_times

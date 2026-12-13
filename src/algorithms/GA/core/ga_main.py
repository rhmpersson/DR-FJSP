# -*- coding: utf-8 -*-
"""
Runs Genetic algorithm on one or more data files and plots the results in a 
Gantt schedule.
"""



import matplotlib.pyplot as plt
import importlib
import src.algorithms.plotters.plotters as plotters
from pathlib import Path
from src.algorithms.GA.core.ga_setup import drfjsp_algorithm
from src.algorithms.GA.decoding.decoder_full import  decode_full
from src.algorithms.GA.decoding.decoder_simple import  decode_simple
from src.algorithms.GA.analysis.metadata import Metadata

from config import OPT_RUNS_DIR
from src.algorithms.plotters.plotting_data import  plotting_variables
from src.algorithms.GA.experiments.experiment_runner import run_ga_random_seed
from src.algorithms.GA.validation.validation import validate_plotted_machine_segments, validate_plotted_worker_segments
from src.algorithms.GA.utils.utils import file_list
from src.algorithms.GA.monitoring.termination import TimeOrNoImprovementTermination

def decode_solution(problem, dataset_type, sequence, machine, worker):
    """
    Selects which decoder to used based on dataset type.
    """
    if dataset_type == "standard_worker":
        return decode_simple(problem, sequence, machine, worker)
    elif dataset_type == "full" or dataset_type =='BM':
        return decode_full(problem, sequence, machine, worker)
    else:
        raise ValueError(f"Unknown dataset_type: {dataset_type}")

  
def main():
    # Set which dataset type is used
    named = False #For working with unanonymized dataset.
    dataset_type = "BM"
    mac_wac_crossover = False #Parameter search revealed these operators were disruptive
    prop_seed = True #Proportional seeding strategy
    # Lists the name of the datasets to be run
    list_of_files = [
       "BM201512_002.txt"
        ]
    #Set GA parameters
    params = {
        "pop_size": 25,
        "pressure": 6,
        "cx_prob" : 0.3,
        "mut_prob": 0.8,
        "osc_prob": 0.3,
        "mac_prob": 0.3,
        "wac_prob": 0.3,
        "seed": -1,
        "objective_mode":"completion_sum",
        "experiment" : "test_run",
    }
    
    #Set termination criterion.
    termination = TimeOrNoImprovementTermination(
        max_seconds=60,     # timeout
        max_gen=50,       # fallback cap,generations
        patience=1000,        # stop after  gens without improvement
        min_delta=1.0,       # improvement must be at least min_delta fitness unit
        debug=False
    )
    
    #Generate list of filepaths to data.
    instances = file_list(dataset_type, list_of_files)
    for i,(filename_indexed, filename_named, filename_prop) in enumerate(instances):
        # Get algorithm and problem instance
        instance_path = Path(filename_indexed)
        instance_name = instance_path.stem
        params["instance"] = instance_name
        print(f"Running instance {list_of_files[i]}")
        scheduling_problem, algorithm, crossover, mutation, callback = drfjsp_algorithm(
            filename_indexed,
            filename_prop,
            dataset_type,
            pop_size=params["pop_size"],
            pressure=params["pressure"],
            cx_prob=params["cx_prob"],
            mut_prob=params["mut_prob"],
            osc_prob=params["osc_prob"],
            mac_prob=params["mac_prob"],
            wac_prob=params["wac_prob"],
            objective_mode=params["objective_mode"],
            print_every=10,
            printing=True,
            seed=True,
            mac_wac_crossover=mac_wac_crossover,
            prop_seed =prop_seed
        )

        
        experiment_name = "random_seed"
        EXPERIMENTS = {
            "random_seed" : run_ga_random_seed
            }
        if experiment_name  not in EXPERIMENTS:
            raise ValueError(f"Unknown experiment: {experiment_name}")
            
        #Run experiment 
        res = EXPERIMENTS[experiment_name](
            algorithm,
            scheduling_problem,
            crossover,
            mutation,
            callback,
            params = params,
            runs_dir = OPT_RUNS_DIR,
            number_of_generations=50,
            termination=termination
            
        )
        
        #Extract best solution and decode
        best_x = res.X
        sequence, machine, worker = scheduling_problem.split_chromosome(best_x)
        schedule,metrics = decode_solution(
            scheduling_problem, dataset_type, sequence, machine, worker
        )
    
        #Prepare plotting
        metadata = Metadata(filename_named, dataset_type)
        schedule_labeled = metadata.label_schedule(schedule)
    
        machine_ids, ypos_machines, worker_ids, ypos_workers = plotting_variables(schedule_labeled)
        
        if named == True:
            worker_labels = {i: metadata.index_to_label_worker[i] for i in worker_ids}
            machine_labels = {i: metadata.index_to_label_machine[i] for i in machine_ids}
    
            machines = (machine_ids, machine_labels)
            workers = (worker_ids, worker_labels)
        else:
            machines = (machine_ids, machine_ids)
            workers = (machine_ids, machine_ids)
        
        #Validate schedule
        validate_plotted_worker_segments(schedule_labeled)
        validate_plotted_machine_segments(schedule_labeled)
        
        # Plot
        importlib.reload(plotters)
        fig, ax = plotters.worker_schedule_plotter2(schedule_labeled, workers, ypos_workers, named=named)
        plt.tight_layout()
    
        fig, ax = plotters.machine_schedule_plotter2(schedule_labeled, machines, ypos_machines, named=named)
        plt.tight_layout()


if __name__ == "__main__":
    main()


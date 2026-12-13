# -*- coding: utf-8 -*-
"""
Contains function to setup GA classes, problem, algorithm and operators.
"""
import pandas as pd
from pymoo.algorithms.soo.nonconvex.ga import GA

from pymoo.operators.selection.tournament import TournamentSelection
from pymoo.algorithms.soo.nonconvex.ga import comp_by_cv_and_fitness
from src.algorithms.GA.problem.problem import DRFJSP_Problem
from src.algorithms.GA.sampling.sampling import DRFJSP_Sampling
from src.algorithms.GA.operators.crossover import DRFJSP_Crossover
from src.algorithms.GA.operators.mutation import DRFJSP_Mutation
from src.algorithms.GA.operators.duplicates import DRFJSP_DuplicateElimination
from src.algorithms.GA.monitoring.callback import DRFJSP_Callback
from src.algorithms.heuristics.baseline import forward_scheduler_chromosome

def drfjsp_algorithm(filename_indexed,
                     filename_prop,
                     dataset_type,
                     pop_size = 100,
                     pressure=2,
                     cx_prob=1,
                     mut_prob=0.1,
                     osc_prob=.3,
                     mac_prob=0.3,
                     wac_prob=0.3,
                     objective_mode="makespan",
                     print_every=10,
                     printing=False,
                     seed=True,
                     mac_wac_crossover=True,
                     prop_seed = True
                     ):
    """
    Sets up the Genetic Algorithm for the DRFJSP given data files, GA parameters
    objective function, runtime seetings and seeding strategy.
    """

    scheduling_problem = DRFJSP_Problem(filename_indexed, dataset_type=dataset_type, objective_mode=objective_mode)
    
    #Save dataset to problem class and store due dates and due times.
    if dataset_type != 'BM':
        due_dates = pd.read_csv(
            filename_prop,
            sep=";",                    
            parse_dates=["Due date", "Created date", "Start date", "End date"]
        )
        scheduling_problem.set_due_dates(due_dates)

    if dataset_type != 'BM':    
        scheduling_problem.get_due_time()
    else: 
        scheduling_problem.get_due_time(date_format='BM')

        
    scheduling_problem.forward_schedule,_ = forward_scheduler_chromosome(scheduling_problem, scheduling_problem.due_dates)
    scheduling_problem.set_baseline()
    
    crossover=DRFJSP_Crossover(prob=cx_prob,mac_wac_crossover=mac_wac_crossover)
    mutation=DRFJSP_Mutation(prob=mut_prob,
                             osc_prob=osc_prob,
                             mac_prob=mac_prob,
                             wac_prob=wac_prob)

    callback = DRFJSP_Callback(crossover, mutation,print_every=print_every,printing=printing)
    algorithm = GA(
        pop_size=pop_size,
        sampling=DRFJSP_Sampling(seed=seed,prop_seed=prop_seed),
        selection=TournamentSelection(pressure=pressure,func_comp=comp_by_cv_and_fitness),
        crossover=crossover,
        mutation=mutation,
        eliminate_duplicates=DRFJSP_DuplicateElimination()
    )
    return  scheduling_problem,algorithm, crossover, mutation, callback
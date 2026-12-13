from src.algorithms.GA.problem.problem import DRFJSP_Problem
from src.algorithms.heuristics.baseline import forward_scheduler_chromosome
from src.data_processing.parsers.file_parser import parse_instance_BM
import pandas as pd
from time import perf_counter


def heuristic_solver(instance):
    scheduling_problem=DRFJSP_Problem(
        instance,
        dataset_type="full",objective_mode="makespan")


    due_dates = pd.read_csv(
            "../../../data/dates/dates.csv",
            sep=";",                    # important if semicolon separated
            #parse_dates=["Due date", "Created date", "Start date", "End date"]
        )

    scheduling_problem.set_due_dates(due_dates)
    scheduling_problem.get_due_time(date_format="minutes")
    t0=perf_counter()
    scheduling_problem.forward_schedule, _  = forward_scheduler_chromosome(scheduling_problem, due_dates)
    runtime=perf_counter()-t0
    scheduling_problem.set_baseline()
    scheduling_problem.set_due_dates(due_dates)

    return runtime,scheduling_problem.forward_schedule["tardiness"],scheduling_problem.forward_schedule["tardy"]

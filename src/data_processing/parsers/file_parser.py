import pandas as pd
import random
import numpy as np
from config import DATA_DIR
def parse_instance_BM(filename):
    """
    Extended DRFJSP parser with operation types.

    Format:
    Header:
        num_jobs num_machines num_workers

    For each job:
        k w1 w2 ... wk

        group num_operations
            For each operation:
                TYPE num_machine_options
                    (machine, p_human, p_machine)
    """
    with open(filename, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]

    num_jobs, num_machines, num_workers = map(int, lines[0].split())

    jobs = {}
    job_workers = {}
    job_groups = {}
    op_types = {}  #

    line_index = 1
    total_num_operations = 0

    for job_index in range(num_jobs):
        #Workers
        tokens = lines[line_index].split()
        line_index += 1

        k = int(tokens[0])
        workers = list(map(int, tokens[1:]))

        if len(workers) != k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index] = workers

        #Operations
        tokens = lines[line_index].split()
        line_index += 1

        index = 0

        group = int(tokens[index])
        index += 1
        job_groups[job_index] = group

        num_operations = int(tokens[index])
        total_num_operations += num_operations
        index += 1

        operations = {}

        for op_index in range(num_operations):
            #operation type
            op_type = tokens[index]
            index += 1

            op_types[(job_index, op_index)] = op_type

            num_machine_options = int(tokens[index])
            index += 1

            machine_list = []

            for _ in range(num_machine_options):
                machine = int(tokens[index])
                p_human = int(tokens[index + 1])
                p_machine = int(tokens[index + 2])
                setup=int(tokens[index + 3])
                transit=int(tokens[index + 4])
                queue=int(tokens[index + 5])
                index=index + 6

                machine_list.append((machine, (p_human, p_machine,setup, transit, queue)))

            operations[op_index] = machine_list

        jobs[job_index] = operations

    # ---- Normalize worker IDs ----
    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))
    worker_map = {v: i for i, v in enumerate(unique_job_workers)}

    job_workers = {
        k: [worker_map[x] for x in sub]
        for k, sub in job_workers.items()
    }

    # ---- Normalize machine IDs
    all_machines = [
        machine
        for job in jobs.values()
        for operation in job.values()
        for (machine, _) in operation
    ]

    unique_machines = list(dict.fromkeys(all_machines))
    machine_map = {v: i for i, v in enumerate(unique_machines)}

    jobs = {
        j: {
            o: [(machine_map[m], t) for (m, t) in ops]
            for o, ops in job.items()
        }
        for j, job in jobs.items()
    }

    processing_time_human = {}
    processing_time_machine = {}
    setup_time={}
    transit_time={}
    queue_time={}

    for j, job in jobs.items():
        for o, machine_list in job.items():
            for (machine, (pt_h, pt_m,s,tr,q)) in machine_list:
                processing_time_human[(j, o, machine)] = pt_h
                processing_time_machine[(j, o, machine)] = pt_m
                setup_time[(j,o,machine)]=s
                transit_time[(j,o,machine)]=tr
                queue_time[(j,o,machine)]=q
    np.random.seed(42)
    arr_random = np.random.randint(0, 1440, size=(len(jobs), 4))
    due_dates = pd.DataFrame(arr_random, columns=["Due date", "Created date", "Start date", "End date"])
    due_dates.to_csv(f"{DATA_DIR}/prod_dates/dates.csv",sep=";",index=False)

    return (
        num_jobs,
        num_machines,
        num_workers,
        jobs,
        job_workers,
        job_groups,
        op_types,
        processing_time_human,
        processing_time_machine,
        setup_time,
        transit_time,
        queue_time,
        total_num_operations,
        due_dates
    )


def get_due_time(filepath, date_format="date"):
    df = pd.read_csv(filepath, sep=";", parse_dates=["Due date", "Created date", "Start date", "End date"])

    if date_format == "date":
        min_date = df["Start date"].min()
        df["day_idx"] = (df["End date"].dt.normalize() - min_date.normalize()).dt.days
        df["due_time"] = 480 + 480 * df["day_idx"]
        return df["due_time"].astype(int).tolist()
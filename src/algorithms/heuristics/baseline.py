# -*- coding: utf-8 -*-
"""
Contains heursistic greedy algorithms
"""
import numpy as np
from src.algorithms.GA.decoding.decoder_full import  compute_start_time
from src.algorithms.GA.validation.validation import check_machine_overlaps, check_worker_overlaps
from src.algorithms.GA.decoding.decoder_full import decode_full
from collections import Counter
from time import perf_counter


def get_lateness(problem, Cj, job):
    lateness = Cj-problem.due_times[job]   
    return lateness

def get_sorted_job_ids(
    due_dates,
    total_processing_time=None,
    sort_key1="Due date",
    sort_key2="Created date",
    proc_time_rule=None,
    proc_time_primary=False,
):
    """
    Build sorted job IDs for dispatching / heuristic seeding.

    Parameters
    ----------
    due_dates : pd.DataFrame
        Indexed by job ID.
    total_processing_time : array-like or None
        One total processing time per job ID.
    sort_key1 : str or None
        First date-based sort key.
    sort_key2 : str or None
        Second date-based sort key.
    proc_time_rule : {"SPT", "LPT", None}
        Whether to include processing time in sorting.
    proc_time_primary : bool
        If True, processing time is primary key.
        If False, processing time is added after date keys
        as a lower-priority tie-break unless you reorder manually.
    """
    keys = []

    if proc_time_rule is not None:
        if total_processing_time is None:
            raise ValueError("total_processing_time is required when proc_time_rule is used")
        pt = np.asarray(total_processing_time)
        if proc_time_rule == "SPT":
            pt_key = pt
        elif proc_time_rule == "LPT":
            pt_key = -pt
        else:
            raise ValueError(f"Unknown proc_time_rule: {proc_time_rule}")
    else:
        pt_key = None

    date1 = due_dates[sort_key1].to_numpy() if sort_key1 is not None else None
    date2 = due_dates[sort_key2].to_numpy() if sort_key2 is not None else None

    # lexsort: last key = primary
    if proc_time_primary:
        if date2 is not None:
            keys.append(date2)
        if date1 is not None:
            keys.append(date1)
        if pt_key is not None:
            keys.append(pt_key)
    else:
        if pt_key is not None:
            keys.append(pt_key)
        if date2 is not None:
            keys.append(date2)
        if date1 is not None:
            keys.append(date1)

    if not keys:
        raise ValueError("At least one sorting key must be provided")

    order = np.lexsort(tuple(keys))
    sorted_job_ids = due_dates.index.to_numpy()[order].astype(int).tolist()
    return sorted_job_ids


def compute_schedule_metrics(schedule, problem):
    """
    Compute final schedule metrics from a fully finalized schedule.
    
    Returns:
        dict with makespan, C_sum, tardiness, nr_tardy_jobs
    """
    job_completion = np.zeros(problem.number_of_jobs, dtype=int)

    # Final completion time for each job
    for row in schedule:
        job = int(row["job"])
        finish_time = int(row["finish_time_job"])
        job_completion[job] = max(job_completion[job], finish_time)

    makespan = int(job_completion.max()) if len(job_completion) > 0 else 0
    C_sum = int(job_completion.sum())

    tardiness = 0
    nr_tardy_jobs = 0

    for job, Cj in enumerate(job_completion):
        tard = max(0, Cj - problem.due_times[job])
        tardiness += tard
        if tard > 0:
            nr_tardy_jobs += 1

    return {
        "makespan": makespan,
        "C_sum": int(C_sum),
        "tardiness": int(tardiness),
        "nr_tardy_jobs": int(nr_tardy_jobs),
    }
def make_lookup_tables(number_of_jobs, jobs, job_workers):

    processing_time_lookup = {}
    feasible_machines ={}
    operation_vector = []
    feasible_workers ={}
    last_operation = []
    #Create lookup tables
    for j in range(number_of_jobs):
        feasible_workers[j] = list(job_workers[j])
        last_operation.append(len(jobs[j])-1) #Indexed from 0
        for o in range(len(jobs[j])):
            operation_vector.append(j)
            feasible_machines[j,o] = []

            for m_id, pt in jobs[j][o]:
                processing_time_lookup[(j, o, m_id)] = pt
                feasible_machines[j,o].append(m_id)
    operation_vector = np.array(operation_vector)
    return processing_time_lookup, feasible_machines, operation_vector, feasible_workers, last_operation



def get_tardiness(problem, Cj, job):
    tardiness = max(0,Cj-problem.due_times[job])   
    return tardiness


def recompute_row_times(row):
    start_time = row["start_time"]
    setup_time = row["setup_time"]
    processing_time_human = row["processing_time_human"]
    processing_time_machine = row["processing_time_machine"]
    queue_time = row["queue_time"]
    transit_time = row["transit_time"]

    setup_end = start_time + setup_time
    worker_proc_end = setup_end + processing_time_human
    machine_proc_end = setup_end + processing_time_machine

    transit_start = worker_proc_end
    transit_end = worker_proc_end + transit_time

    remaining_transit_on_machine = max(0, transit_end - machine_proc_end)
    machine_tail = max(queue_time, remaining_transit_on_machine)

    finish_time_worker = transit_end
    finish_time_machine = machine_proc_end + machine_tail
    finish_time_job = max(finish_time_worker, finish_time_machine)

    row["setup_start"] = start_time
    row["setup_end"] = setup_end
    row["worker_proc_start"] = setup_end
    row["worker_proc_end"] = worker_proc_end
    row["machine_proc_start"] = setup_end
    row["machine_proc_end"] = machine_proc_end
    row["transit_start"] = transit_start
    row["transit_end"] = transit_end
    row["queue_start"] = machine_proc_end
    row["queue_end"] = finish_time_machine
    row["finish_time_worker"] = finish_time_worker
    row["finish_time_machine"] = finish_time_machine
    row["finish_time_job"] = finish_time_job
    row["duration_job"] = finish_time_job - start_time
    return row


def forward_scheduler(scheduling_problem,
                      due_dates,
                      sort_key1="End date",
                      sort_key2="Created date",
                      sort_proc_time=None,
                      proc_time_primary=False):
    """ 
    Generates a greedy schedule by sorting the jobs to a priority rule.
    Implements jjob chnage, workbennch and pool change transit/cleaning time
    """
    jobs = scheduling_problem.jobs.copy()
    number_of_jobs=scheduling_problem.number_of_jobs
    number_of_workers = scheduling_problem.number_of_workers
    total_processing_time = np.array(scheduling_problem.total_processing_time)

    job_workers = scheduling_problem.job_workers.copy()
    job_pools = scheduling_problem.job_pools.copy()
    last_operation = scheduling_problem.last_operation.copy()

    sorted_job_ids = get_sorted_job_ids(
        due_dates,
        total_processing_time=total_processing_time,
        sort_key1=sort_key1,
        sort_key2=sort_key2,
        proc_time_rule=sort_proc_time,
        proc_time_primary=proc_time_primary,
    )
  

    # Setup machine and worker availability lookup tables
    schedule = []
    makespan = 0
    C_sum = 0
    tardiness = 0
    nr_tardy_jobs = 0

    job_change_time = 10
    machine_change_time = 20
    pool_change_time = 30

    # Lookup tables for when machine and worker are available next
    (processing_time_lookup, 
     feasible_machines, 
     operation_vector,
     feasible_workers,
     last_operation) = make_lookup_tables(number_of_jobs, jobs, job_workers)
    
    machine_availability = np.zeros(scheduling_problem.number_of_machines,dtype=int)
    worker_availability = np.zeros(scheduling_problem.number_of_workers,dtype=int)

    # When can the job be continued for the next operation
    job_availability = np.zeros(number_of_jobs,dtype=int)

    # Lookup tables for where the worker started previous job
    worker_prev_job = -np.ones([number_of_workers,2],dtype=int)

    worker_prev_job_start_machine = -np.ones(number_of_workers,dtype=int)
    # Lookup tables for which pool worker was placed previous job
    worker_prev_pool= -np.ones(number_of_workers,dtype=int)
    machine_prev_row = -np.ones(scheduling_problem.number_of_machines, dtype=int)

    jobs = {j: jobs[j] for j in sorted_job_ids}
    job_workers = {w: job_workers[w] for w in sorted_job_ids}
    job_pools = {p : job_pools[p] for p in sorted_job_ids}
    check_overlaps = False
    
    #For each job in job dictionary
    row = 0
    for j, job_line in jobs.items():
        # Select first, earliest avaialable worker
        job = int(j)
        #Need to convert to which machine idx in order
        current_pool = job_pools[job]
        workers = job_workers[j]
        workers_avail_times = worker_availability[workers]
        # If only more than one worker available at the same time, pick the first
        # Worker id and worker avaialble time
        earliest_worker_idx = int(np.argmin(workers_avail_times))
        selected_worker = int(workers[earliest_worker_idx])
        
        #For each operation, find best machine
        for i, operations in job_line.items():
            operation = int(i)

            #Machine ids for this operation, machien id in machine[0]
            machine_ids = [machine[0] for machine in operations]  
            
            
            machine_avail_times= machine_availability[machine_ids] #Get time availabilty for each machine
            best_idx = int(np.argmin(machine_avail_times))

            #If only more than one machine available at the same time, pick the first
            
            selected_machine=int(machine_ids[best_idx]) # Selected worker for job
           #NOT SORTED
            processing_time = processing_time_lookup[(job, operation, selected_machine)]
            
            (processing_time_human,
             processing_time_machine,
             setup_time, transit_time,
             queue_time) = processing_time

    
            if (worker_prev_job[selected_worker,0]!=job 
                and worker_prev_job[selected_worker,0] != -1):
                prev_row = worker_prev_job[selected_worker,1]

                prev_machine = schedule[prev_row]["machine"]
                prev_row = worker_prev_job[selected_worker,1]
                transit_time_change = 0
                old_finish = schedule[prev_row]["finish_time_worker"]
                if (worker_prev_pool[selected_worker] != current_pool 
                    and worker_prev_pool[selected_worker] != -1):
                    transit_time_change=pool_change_time

                elif worker_prev_job_start_machine[selected_worker] != selected_machine :
                    #and operation == 0): 
                    transit_time_change=machine_change_time
                else:
                    transit_time_change=job_change_time
                
                if machine_prev_row[prev_machine] == prev_row:
                    schedule[prev_row]["transit_time"] = transit_time_change
                    schedule[prev_row]=recompute_row_times(schedule[prev_row])
                    new_finish = schedule[prev_row]["finish_time_worker"]
                   
                    new_finish = schedule[prev_row]["finish_time_worker"]
                    
                    if new_finish > old_finish:
                        print(
                            f"Worker {selected_worker}: extended prev row {prev_row} "
                            f"from {old_finish} to {new_finish}, current job={job}, op={operation}"
                        )
                    worker_availability[selected_worker] = schedule[prev_row]["finish_time_worker"]
                    prev_machine = schedule[prev_row]["machine"]
                    machine_availability[prev_machine] = schedule[prev_row]["finish_time_machine"]
                else:
                    # row is no longer the latest on that machine
                    # cannot safely extend it retroactively
                    worker_availability[selected_worker] = schedule[prev_row]["finish_time_worker"]
            
            
            (start_time, 
             worker_free, 
             machine_free, 
             job_free)= compute_start_time(selected_machine,
                                            selected_worker, 
                                            job,machine_availability,
                                            worker_availability,
                                            job_availability,
                                            i, operation)
                                           
            machine_worker_diff = processing_time_machine-processing_time_human
            machine_worker_diff = max(0, machine_worker_diff)                         
            
            
            setup_end = start_time + setup_time
            worker_proc_end = setup_end + processing_time_human
            machine_proc_end = setup_end + processing_time_machine
            
            transit_start = worker_proc_end
            transit_end = worker_proc_end + transit_time
            
            remaining_transit_on_machine = max(0, transit_end - machine_proc_end)
            machine_tail = max(queue_time, remaining_transit_on_machine)
            
            finish_time_worker = transit_end
            finish_time_machine = machine_proc_end + machine_tail

            latest_finish_time = max(finish_time_worker, finish_time_machine)

            makespan = max(makespan, latest_finish_time)
            if last_operation[job] == operation:
                C_sum += latest_finish_time
                tard = get_tardiness(scheduling_problem, latest_finish_time, job)
                if tard > 0:
                    nr_tardy_jobs+=1
                tardiness += tard
           

            schedule.append({
                "job": job,
                "operation" : operation,
                "machine" : selected_machine, 
                "worker" : selected_worker,
                "processing_time_machine":processing_time_machine,
                "processing_time_human":processing_time_human,
                "start_time" : start_time, 
                "setup_time" : setup_time,
                "queue_time" : queue_time,
                "transit_time" : transit_time,
                "finish_time_worker": finish_time_worker,
                "finish_time_machine": finish_time_machine,
                "finish_time_job": latest_finish_time, 
                "duration_job": latest_finish_time - start_time,
                "setup_start": start_time,
                "setup_end": setup_end,
                "worker_proc_start": setup_end,
                "worker_proc_end": worker_proc_end,
                "machine_proc_start": setup_end,
                "machine_proc_end": machine_proc_end,
                "queue_start": machine_proc_end,
                "queue_end": machine_proc_end+machine_tail,
                "transit_start" : transit_start ,
                "transit_end" : finish_time_worker,


                })
            if start_time < worker_availability[selected_worker]:
                print(
                    f"INCONSISTENT START: worker={selected_worker}, "
                    f"start={start_time}, worker_avail={worker_availability[selected_worker]}, "
                    f"job={job}, op={operation}"
                )
            machine_prev_row[selected_machine] = row
            #Update lookup tables
            worker_availability[selected_worker] = finish_time_worker
            machine_availability[selected_machine] = finish_time_machine

            worker_prev_job_start_machine[selected_worker] = selected_machine
            #Update previous pool
            worker_prev_pool[selected_worker] = current_pool
            worker_prev_job[selected_worker,0] = job
            worker_prev_job[selected_worker,1] = row
            job_availability[job] = max(finish_time_worker, finish_time_machine)
            row+=1
            if check_overlaps:
                check_worker_overlaps(schedule)
                check_machine_overlaps(schedule)



    metrics ={
        "makespan": makespan,
        "C_sum": C_sum,
        "tardiness": tardiness,
        "nr_tardy_jobs": nr_tardy_jobs,
        }
   #metrics = compute_schedule_metrics(schedule, scheduling_problem)
    print(f"Makespan: {metrics['makespan']}")
    print(f"C_sum: {metrics['C_sum']}")
    print(f"Tardiness: {metrics['tardiness']}")
    print(f"Nr tardy jobs: {metrics['nr_tardy_jobs']}")
        

    return metrics, schedule

# USE THIS ONE
def forward_scheduler_chromosome(scheduling_problem,
                      due_dates,
                      sort_key1="End date",
                      sort_key2="Created date",
                      sort_proc_time=None,
                      proc_time_primary=False):
    """ 
    Schedules jobs accoring to priorty rule.
    The assignments are stored in a chromosome (OSC,MAC, WAC) and the run
    through a GA decoder to ensure equivalent constraints are fullfilled.
    """
    jobs = scheduling_problem.jobs.copy()
    number_of_jobs=scheduling_problem.number_of_jobs
    number_of_workers = scheduling_problem.number_of_workers
    total_processing_time = np.array(scheduling_problem.total_processing_time)
    osc = np.zeros(scheduling_problem.number_of_mac_genes,dtype=int)
    mac = np.zeros(scheduling_problem.number_of_mac_genes,dtype=int)
    wac = np.zeros(scheduling_problem.number_of_wac_genes,dtype=int)
   

    job_workers = scheduling_problem.job_workers.copy()
    job_pools = scheduling_problem.job_pools.copy()
    last_operation = scheduling_problem.last_operation.copy()

     
    sorted_job_ids = get_sorted_job_ids(
        due_dates,
        total_processing_time=total_processing_time,
        sort_key1=sort_key1,
        sort_key2=sort_key2,
        proc_time_rule=sort_proc_time,
        proc_time_primary=proc_time_primary,
    )

    #Setup machine and worker availability lookup tables
    schedule = []
    makespan = 0
    C_sum = 0
    tardiness = 0
    nr_tardy_jobs = 0
    lateness = 0

    job_change_time = 10
    machine_change_time = 20
    pool_change_time = 30

    # Lookup tables for when machine and worker are available next
    (processing_time_lookup, 
     feasible_machines, 
     operation_vector,
     feasible_workers,
     last_operation) = make_lookup_tables(number_of_jobs, jobs, job_workers)
    
    machine_availability = np.zeros(scheduling_problem.number_of_machines,dtype=int)
    worker_availability = np.zeros(scheduling_problem.number_of_workers,dtype=int)

    # Keep track of which operation is next in the job, counted by occurence
    next_operation = np.zeros(number_of_jobs, dtype=int)
    # When can the job be continued for the next operation
    job_availability = np.zeros(number_of_jobs,dtype=int)

    # Lookup tables for where the worker started previous job
    worker_prev_job = -np.ones([number_of_workers,2],dtype=int)

    worker_prev_job_start_machine = -np.ones(number_of_workers,dtype=int)
    # Lookup tables for which pool worker was placed previous job
    worker_prev_pool= -np.ones(number_of_workers,dtype=int)
    machine_prev_row = -np.ones(scheduling_problem.number_of_machines, dtype=int)
    job_prev_machine = -np.ones(scheduling_problem.number_of_jobs, dtype=int)

    jobs = {j: jobs[j] for j in sorted_job_ids}
    job_workers = {w: job_workers[w] for w in sorted_job_ids}
    job_pools = {p : job_pools[p] for p in sorted_job_ids}
    check_overlaps = False

    
    #For each job in job dictionary
    row = 0
    for j, job_line in jobs.items():
        # Select first, earliest avaialable worker
        job = int(j)
        #Need to convert to which machine idx in order
        current_pool = job_pools[job]
        workers = job_workers[j]
        workers_avail_times = worker_availability[workers]
        # If only more than one worker available at the same time, pick the first
        # Worker id and worker avaialble time
        earliest_worker_idx = int(np.argmin(workers_avail_times))
        selected_worker = int(workers[earliest_worker_idx])
        
        #Keep track of when each operation will start and which machine to pick
        prev_finish_time = worker_availability[selected_worker]  # when this worker is free
        #For each operation, find best machine
        for i, operations in job_line.items():
            operation = int(i)

            #Machine ids for this operation, machien id in machine[0]
            machine_ids = [machine[0] for machine in operations]  
            
            worker_ready_time = prev_finish_time
            
            machine_avail_times= machine_availability[machine_ids] #Get time availabilty for each machine
            best_idx = int(np.argmin(machine_avail_times))

            #If only more than one machine available at the same time, pick the first
            
            selected_machine=int(machine_ids[best_idx]) # Selected worker for job
           #NOT SORTED
            processing_time = processing_time_lookup[(job, operation, selected_machine)]
            
            (processing_time_human,
             processing_time_machine,
             setup_time, transit_time,
             queue_time) = processing_time
           #Change to check previous job and update
           #!!! Change varaible sof previous job
            human_active = processing_time_human > 0
            machine_active = processing_time_machine > 0
           
           
            machine_change_setup = 0
        
            if machine_active:
                prev_machine = job_prev_machine[job]
                if prev_machine != -1 and prev_machine != selected_machine:
                    machine_change_setup = machine_change_time
            (start_time, 
             worker_free, 
             machine_free, 
             job_free)= compute_start_time(selected_machine,
                                            selected_worker, 
                                            job,machine_availability,
                                            worker_availability,
                                            job_availability,
                                            i, operation, True, True,
                                            machine_change_setup,worker_change_setup=0)
                                           
            machine_worker_diff = processing_time_machine-processing_time_human
            machine_worker_diff = max(0, machine_worker_diff)                         
            
            
            setup_end = start_time + setup_time
            worker_proc_end = setup_end + processing_time_human
            machine_proc_end = setup_end + processing_time_machine
            
            transit_start = worker_proc_end
            transit_end = worker_proc_end + transit_time
            
            remaining_transit_on_machine = max(0, transit_end - machine_proc_end)
            machine_tail = max(queue_time, remaining_transit_on_machine)
            
            finish_time_worker = transit_end
            finish_time_machine = machine_proc_end + machine_tail

            latest_finish_time = max(finish_time_worker, finish_time_machine)

            makespan = max(makespan, latest_finish_time)
            if last_operation[job] == operation:
                C_sum += latest_finish_time
                tard = get_tardiness(scheduling_problem, latest_finish_time, job)
                late = get_lateness(scheduling_problem, latest_finish_time, job)
                if tard > 0:
                    nr_tardy_jobs+=1
                tardiness += tard
                lateness += late
           
            osc[row] = job
            mac[row] = selected_machine
            wac[row] = selected_worker

            schedule.append({
                "job": job,
                "operation" : operation,
                "machine" : selected_machine, 
                "worker" : selected_worker,
                "processing_time_machine":processing_time_machine,
                "processing_time_human":processing_time_human,
                "start_time" : start_time, 
                "setup_time" : setup_time,
                "queue_time" : queue_time,
                "transit_time" : transit_time,
                "finish_time_worker": finish_time_worker,
                "finish_time_machine": finish_time_machine,
                "finish_time_job": latest_finish_time, 
                "duration_job": latest_finish_time - start_time,
                "setup_start": start_time,
                "setup_end": setup_end,
                "worker_proc_start": setup_end,
                "worker_proc_end": worker_proc_end,
                "machine_proc_start": setup_end,
                "machine_proc_end": machine_proc_end,
                "queue_start": machine_proc_end,
                "queue_end": machine_proc_end+machine_tail,
                "transit_start" : transit_start ,
                "transit_end" : finish_time_worker,


                })
            if start_time < worker_availability[selected_worker]:
                print(
                    f"INCONSISTENT START: worker={selected_worker}, "
                    f"start={start_time}, worker_avail={worker_availability[selected_worker]}, "
                    f"job={job}, op={operation}"
                )
            machine_prev_row[selected_machine] = row
            #Update lookup tables
            worker_availability[selected_worker] = finish_time_worker
            machine_availability[selected_machine] = finish_time_machine
            #We want worker to keep first workbench in a job if possible
            #if operation == 0:
            worker_prev_job_start_machine[selected_worker] = selected_machine
            #Update previous pool
            worker_prev_pool[selected_worker] = current_pool
            worker_prev_job[selected_worker,0] = job
            worker_prev_job[selected_worker,1] = row
            job_availability[job] = max(finish_time_worker, finish_time_machine)
            row+=1
            if check_overlaps:
                check_worker_overlaps(schedule)
                check_machine_overlaps(schedule)




    schedule, metrics = decode_full(scheduling_problem, osc, mac, wac)
        

    return metrics, schedule


def run_greedy_benchmark(scheduling_problem,
                      due_dates,
                      sort_key1=None,
                      sort_key2=None,
                      sort_proc_time="SPT",
                      proc_time_primary=True):
    """
    forward_schedule_chromosome adapted to return metrics, runtime and string "sat"
    to resuse functions for multiple instances developt for solvers and GA.
    """
    
    t0 = perf_counter()

    jobs = scheduling_problem.jobs.copy()
    number_of_jobs=scheduling_problem.number_of_jobs
    number_of_workers = scheduling_problem.number_of_workers
    total_processing_time = np.array(scheduling_problem.total_processing_time)
    osc = np.zeros(scheduling_problem.number_of_mac_genes,dtype=int)
    mac = np.zeros(scheduling_problem.number_of_mac_genes,dtype=int)
    wac = np.zeros(scheduling_problem.number_of_wac_genes,dtype=int)
   


    job_workers = scheduling_problem.job_workers.copy()
    job_pools = scheduling_problem.job_pools.copy()
    last_operation = scheduling_problem.last_operation.copy()

     
    sorted_job_ids = get_sorted_job_ids(
        due_dates,
        total_processing_time=total_processing_time,
        sort_key1=sort_key1,
        sort_key2=sort_key2,
        proc_time_rule=sort_proc_time,
        proc_time_primary=proc_time_primary,
    )

    #Setup machine and worker availability lookup tables
    schedule = []
    makespan = 0
    C_sum = 0
    tardiness = 0
    nr_tardy_jobs = 0
    lateness = 0

    job_change_time = 10
    machine_change_time = 20
    pool_change_time = 30

    # Lookup tables for when machine and worker are available next
    (processing_time_lookup, 
     feasible_machines, 
     operation_vector,
     feasible_workers,
     last_operation) = make_lookup_tables(number_of_jobs, jobs, job_workers)
    
    machine_availability = np.zeros(scheduling_problem.number_of_machines,dtype=int)
    worker_availability = np.zeros(scheduling_problem.number_of_workers,dtype=int)

    # When can the job be continued for the next operation
    job_availability = np.zeros(number_of_jobs,dtype=int)

    # Lookup tables for where the worker started previous job
    worker_prev_job = -np.ones([number_of_workers,2],dtype=int)

    worker_prev_job_start_machine = -np.ones(number_of_workers,dtype=int)
    # Lookup tables for which pool worker was placed previous job
    worker_prev_pool= -np.ones(number_of_workers,dtype=int)
    machine_prev_row = -np.ones(scheduling_problem.number_of_machines, dtype=int)
    job_prev_machine = -np.ones(scheduling_problem.number_of_jobs, dtype=int)

    jobs = {j: jobs[j] for j in sorted_job_ids}
    job_workers = {w: job_workers[w] for w in sorted_job_ids}
    job_pools = {p : job_pools[p] for p in sorted_job_ids}
    check_overlaps = False
    
    #For each job in job dictionary
    row = 0
    for j, job_line in jobs.items():
        # Select first, earliest avaialable worker
        job = int(j)
        #Need to convert to which machine idx in order
        current_pool = job_pools[job]
        workers = job_workers[j]
        workers_avail_times = worker_availability[workers]
        # If only more than one worker available at the same time, pick the first
        # Worker id and worker avaialble time
        earliest_worker_idx = int(np.argmin(workers_avail_times))
        selected_worker = int(workers[earliest_worker_idx])
        
        #For each operation, find best machine
        for i, operations in job_line.items():
            operation = int(i)

            #Machine ids for this operation, machien id in machine[0]
            machine_ids = [machine[0] for machine in operations]  
            
            
            machine_avail_times= machine_availability[machine_ids] #Get time availabilty for each machine
            best_idx = int(np.argmin(machine_avail_times))

            #If only more than one machine available at the same time, pick the first
            
            selected_machine=int(machine_ids[best_idx]) # Selected worker for job
           #NOT SORTED
            processing_time = processing_time_lookup[(job, operation, selected_machine)]
            
            (processing_time_human,
             processing_time_machine,
             setup_time, transit_time,
             queue_time) = processing_time

            human_active = processing_time_human > 0
            machine_active = processing_time_machine > 0
            machine_change_setup = 0
        
            if machine_active:
                prev_machine = job_prev_machine[job]
                if prev_machine != -1 and prev_machine != selected_machine:
                    machine_change_setup = machine_change_time
            (start_time, 
             worker_free, 
             machine_free, 
             job_free)= compute_start_time(selected_machine,
                                            selected_worker, 
                                            job,machine_availability,
                                            worker_availability,
                                            job_availability,
                                            i, operation, True, True,
                                            machine_change_setup,worker_change_setup=0)
                                           
            machine_worker_diff = processing_time_machine-processing_time_human
            machine_worker_diff = max(0, machine_worker_diff)                         
            
            
            setup_end = start_time + setup_time
            worker_proc_end = setup_end + processing_time_human
            machine_proc_end = setup_end + processing_time_machine
            
            transit_start = worker_proc_end
            transit_end = worker_proc_end + transit_time
            
            remaining_transit_on_machine = max(0, transit_end - machine_proc_end)
            machine_tail = max(queue_time, remaining_transit_on_machine)
            
            finish_time_worker = transit_end
            finish_time_machine = machine_proc_end + machine_tail

            latest_finish_time = max(finish_time_worker, finish_time_machine)

            makespan = max(makespan, latest_finish_time)
            if last_operation[job] == operation:
                C_sum += latest_finish_time
                tard = get_tardiness(scheduling_problem, latest_finish_time, job)
                late = get_lateness(scheduling_problem, latest_finish_time, job)
                if tard > 0:
                    nr_tardy_jobs+=1
                tardiness += tard
                lateness += late
           
            osc[row] = job
            mac[row] = selected_machine
            wac[row] = selected_worker

            schedule.append({
                "job": job,
                "operation" : operation,
                "machine" : selected_machine, 
                "worker" : selected_worker,
                "processing_time_machine":processing_time_machine,
                "processing_time_human":processing_time_human,
                "start_time" : start_time, 
                "setup_time" : setup_time,
                "queue_time" : queue_time,
                "transit_time" : transit_time,
                "finish_time_worker": finish_time_worker,
                "finish_time_machine": finish_time_machine,
                "finish_time_job": latest_finish_time, 
                "duration_job": latest_finish_time - start_time,
                "setup_start": start_time,
                "setup_end": setup_end,
                "worker_proc_start": setup_end,
                "worker_proc_end": worker_proc_end,
                "machine_proc_start": setup_end,
                "machine_proc_end": machine_proc_end,
                "queue_start": machine_proc_end,
                "queue_end": machine_proc_end+machine_tail,
                "transit_start" : transit_start ,
                "transit_end" : finish_time_worker,
                })
            if start_time < worker_availability[selected_worker]:
                print(
                    f"INCONSISTENT START: worker={selected_worker}, "
                    f"start={start_time}, worker_avail={worker_availability[selected_worker]}, "
                    f"job={job}, op={operation}"
                )
            machine_prev_row[selected_machine] = row
            #Update lookup tables
            worker_availability[selected_worker] = finish_time_worker
            machine_availability[selected_machine] = finish_time_machine


            worker_prev_job_start_machine[selected_worker] = selected_machine
            #Update previous pool
            worker_prev_pool[selected_worker] = current_pool
            worker_prev_job[selected_worker,0] = job
            worker_prev_job[selected_worker,1] = row
            job_availability[job] = max(finish_time_worker, finish_time_machine)
            row+=1
            if check_overlaps:
                check_worker_overlaps(schedule)
                check_machine_overlaps(schedule)

    schedule, metrics = decode_full(scheduling_problem, osc, mac, wac)

    runtime = perf_counter() - t0     
    res = 'sat'
    makespan = int(metrics['makespan'])
    tardiness = int(metrics["tardiness"])
    nr_tardy_jobs = int(metrics["nr_tardy_jobs"])
    lateness = int(metrics["lateness"])
    c_sum = int(metrics["C_sum"])
    metrics = {
        "makespan": makespan,
        "tardiness": tardiness,
        "nr_tardy_jobs": nr_tardy_jobs,
        "lateness":lateness,
        "c_sum" : c_sum
        }
    return res, metrics, runtime


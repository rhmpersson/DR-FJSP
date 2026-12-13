"""
Fully implemented decoder keeping all the constraints of the model.
"""

import numpy as np
from src.algorithms.GA.validation.validation import check_machine_overlaps, check_worker_overlaps


def decode_full(problem, sequence, machine, worker,check_overlaps=False):
    """ 
    Forward schedule created from chromosomes
    For each operation assign worker and machine according to chromosomes
    Calculate first possible start time
    Keep track of when machine/worker is available next
    Seperate machine and human time
    Add setups times
    Queue times - consider if machine needs to be bound
    """
    schedule = []
    makespan = 0
    C_sum = 0
    tardiness = 0
    nr_tardy_jobs = 0
    lateness = 0
    
    job_change_time = 10
    machine_change_time = 20
    pool_change_time = 30
    
    #Lookup tables for when machine and worker are available next
    machine_availability = np.zeros(problem.number_of_machines,dtype=int)
    worker_availability = np.zeros(problem.number_of_workers,dtype=int)
    
    
    #Keep track of which operation is next in the job, counted by occurence
    next_operation = np.zeros(problem.number_of_jobs, dtype=int)
    #When can the job be continued for the next operation
    job_availability = np.zeros(problem.number_of_jobs,dtype=int)

    #Lookup tables for where the worker started previous job
    worker_prev_job = -np.ones(problem.number_of_workers,dtype=int)

    #Lookup tables for which pool worker was placed previous job
    worker_prev_pool= -np.ones(problem.number_of_workers,dtype=int)
    #Worker next job
    job_prev_machine = -np.ones(problem.number_of_jobs, dtype=int)
    
    job_prev_operation = -np.ones(problem.number_of_jobs, dtype=int)
    job_prev_machine = -np.ones(problem.number_of_jobs, dtype=int)
    job_prev_machine_active = np.zeros(problem.number_of_jobs, dtype=bool)

    for i, job in enumerate(sequence):
        
        job = int(job)
        operation = int(next_operation[job])
        
        selected_machine = int(machine[i])
        selected_worker = int(worker[i])
        current_pool = problem.job_pools[job]
        
        (lookup_machine,
         processing_time_human,
         processing_time_machine,
         setup_time, 
         transit_time, 
         queue_time
         ) = canonical_machine(problem, job, operation, selected_machine)
        

        human_active = processing_time_human > 0
        machine_active = processing_time_machine > 0
        

        machine_change_setup = 0
        prev_op = job_prev_operation[job]
        prev_machine = job_prev_machine[job]
        prev_machine_active = job_prev_machine_active[job]

        if prev_machine != -1 and prev_machine != lookup_machine:
            machine_change_setup = machine_change_time

        if prev_op != -1:
            if ortools_machine_setup_required(
                problem,
                job,
                prev_op,
                operation,
                prev_machine,
                lookup_machine,
                prev_machine_active,
                machine_active,
            ):
                machine_change_setup = machine_change_time
            
        
        worker_change_setup = 0
        if human_active:
            prev_job = worker_prev_job[selected_worker]
            prev_pool = worker_prev_pool[selected_worker]
            
            if (prev_job!=job
                and prev_job != -1):
                worker_change_setup +=job_change_time
            if (prev_pool != current_pool 
                and prev_pool != -1):
                worker_change_setup +=pool_change_time
                

        (start_time, 
         worker_free, 
         machine_free, 
         job_free)= compute_start_time(lookup_machine,
                                        selected_worker, 
                                        job,machine_availability,
                                        worker_availability,
                                        job_availability,
                                        i, operation, human_active, machine_active,
                                        machine_change_setup, worker_change_setup )

                            
        machine_worker_diff = processing_time_machine-processing_time_human
        machine_worker_diff = max(0, machine_worker_diff)    
        setup_end = start_time + setup_time                     


        if human_active and machine_active:
            operation_end = setup_end + max(processing_time_human, processing_time_machine)
            worker_proc_end = operation_end
            machine_proc_end = operation_end
        
            transit_start = operation_end
            transit_end = operation_end + transit_time
        
            machine_tail = max(queue_time, transit_time)
            finish_time_worker = transit_end
            finish_time_machine =operation_end  + machine_tail
        
            latest_finish_time = max(finish_time_worker, finish_time_machine)
        elif machine_active:
            worker_proc_end = 0
            transit_start = 0
            transit_end = 0
            finish_time_worker = 0
        
            machine_proc_end = setup_end + processing_time_machine
            machine_tail = queue_time
            finish_time_machine = machine_proc_end + machine_tail
        
            latest_finish_time = finish_time_machine
        elif human_active:
            worker_proc_end = setup_end + processing_time_human
            transit_start = worker_proc_end
            transit_end = worker_proc_end + transit_time
            finish_time_worker = transit_end
        
            machine_proc_end = 0
            machine_tail = 0
            finish_time_machine = 0
        
            latest_finish_time = finish_time_worker
        
        else:
            raise ValueError(f"Inactive operation: job={job}, op={operation}")



        makespan = max(makespan, latest_finish_time)
        if problem.last_operation[job] == operation:
            tard = get_tardiness(problem, latest_finish_time, job)
            late = get_lateness(problem, latest_finish_time, job)
            C_sum += latest_finish_time

            if tard > 0:
                nr_tardy_jobs+=1
            tardiness += tard
            lateness += late
        
        
        schedule.append({
            "job": job,
            "operation" : operation,
            "machine" : lookup_machine, 
            "selected_machine": selected_machine,  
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
            "pool": current_pool,


            })
        
        #Update lookup tables
        next_operation[job] += 1
        
        if human_active:
            worker_availability[selected_worker] = latest_finish_time
            worker_prev_pool[selected_worker] = current_pool
            worker_prev_job[selected_worker] = job
        
        if machine_active :
            machine_availability[lookup_machine] = latest_finish_time
        job_prev_machine[job] = lookup_machine

        job_availability[job] = max(finish_time_worker, finish_time_machine)
        job_prev_operation[job] = operation
        job_prev_machine[job] = lookup_machine
        job_prev_machine_active[job] = machine_active
        
        metrics ={
            "makespan": makespan,
            "C_sum": C_sum,
            "tardiness": tardiness,
            "nr_tardy_jobs": nr_tardy_jobs,
            "lateness":lateness,
            }
        if check_overlaps:
            check_worker_overlaps(schedule)
            check_machine_overlaps(schedule)

    return schedule, metrics

def compute_start_time(selected_machine,selected_worker,
                       job,machine_availability, 
                       worker_availability, job_availability,
                       i, operation,human_active,machine_active,
                       machine_change_setup, worker_change_setup ):
        """
        Computes earliest possible start times.
        """
        worker_free = (
            worker_availability[selected_worker] + worker_change_setup 
            if human_active else 0
        )
           
        machine_free = (
            machine_availability[selected_machine]
            if machine_active else 0
        )
       
        job_free = job_availability[job] + machine_change_setup
       
        start_time = max(job_free, machine_free, worker_free)
    

        if start_time < worker_free:
            raise ValueError(
                f"Worker overlap at i={i}: "
                f"worker {selected_worker}, start={start_time}, "
                f"worker_available={worker_availability[selected_worker]}, "
                f"job={job}, op={operation}"
            )

        if start_time < machine_free:
            raise ValueError(
                f"Machine overlap at i={i}: "
                f"machine {selected_machine}, start={start_time}, "
                f"machine_available={machine_availability[selected_machine]}, "
                f"job={job}, op={operation}"
            )
        return start_time, worker_free, machine_free, job_free

def get_tardiness(problem, Cj, job):
    tardiness = max(0,Cj-problem.due_times[job])   
    return tardiness

def get_lateness(problem, Cj, job):
    lateness = Cj-problem.due_times[job]   
    return lateness

def build_worker_future_lookup(problem,osc, mac, wac):
    n = len(wac)

    next_idx = np.full(n, -1, dtype=int)
    next_job = np.full(n, -1, dtype=int)
    next_op = np.full(n, -1, dtype=int)
    next_machine = np.full(n, -1, dtype=int)
    next_pool = np.full(n, -1, dtype=int)

    last_active_for_worker = {}
    labels = problem.label_occurrences(osc)
    
    
    for i in range(n - 1, -1, -1):
        job_i, op_i = labels[i]
        m_i = int(mac[i])
        w_i = int(wac[i])
        lookup_m_i, pt_h, pt_m, setup, transit, queue = canonical_machine(
           problem, job_i, op_i, m_i
       )
       
        if w_i in last_active_for_worker:
            j = last_active_for_worker[w_i]
            job_j, op_j = labels[j]
            m_j = int(mac[j])

            lookup_m_j, *_ = canonical_machine(problem, job_j, op_j, m_j)


            next_idx[i] = j
            next_job[i] = job_j
            next_op[i] = op_j
            next_machine[i] = lookup_m_j
            next_pool[i] = problem.job_pools[job_j]
        if pt_h > 0:
            last_active_for_worker[w_i] = i


    return {
        "next_idx": next_idx,
        "next_job": next_job,
        "next_op": next_op,
        "next_machine": next_machine,
        "next_pool": next_pool,
    }

def canonical_machine(problem, job, op, m):
    pt_h, pt_m, setup, transit, queue = problem.processing_time_lookup[(job, op, m)]

    if pt_h > 0 and pt_m == 0:
        m = int(problem.feasible_machines[job, op][0])
        pt_h, pt_m, setup, transit, queue = problem.processing_time_lookup[(job, op, m)]

    return m, pt_h, pt_m, setup, transit, queue

def ortools_machine_setup_required(problem, job, prev_op, curr_op,
                                   prev_machine, curr_machine,
                                   prev_machine_active, curr_machine_active):
    prev_feasible = list(problem.feasible_machines[job, prev_op])
    curr_feasible = list(problem.feasible_machines[job, curr_op])
    
    for m1 in prev_feasible:
        for m2 in curr_feasible:
            if m1 == m2:
                continue

            conds_ok = True

            # If previous op has active machine, OR-Tools requires selected prev machine = m1
            if prev_machine_active and prev_machine != m1:
                conds_ok = False

            # If current op has active machine, OR-Tools requires selected current machine = m2
            if curr_machine_active and curr_machine != m2:
                conds_ok = False

            if conds_ok:
                return True

    return False


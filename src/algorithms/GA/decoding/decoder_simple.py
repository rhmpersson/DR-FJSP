# -*- coding: utf-8 -*-
"""
Prototype decoder 

Starts operation at first available machine/worker time
"""

import numpy as np
from src.algorithms.GA.validation.validation import check_machine_overlaps, check_worker_overlaps

def decode_simple(problem, sequence, machine, worker):
    # Forward schedule created from chromosomes
    # For each operation assign worker and machine according to chromosomes
    # Calculate first possible start time
    # Keep track of when machine/worker is available next
    # Seperate machine and human time

    schedule = []
    makespan = 0
    next_operation = np.zeros(problem.number_of_jobs, dtype=int)
    
    machine_availability = np.zeros([problem.number_of_machines,2])
    machine_availability[:,0] = np.arange(problem.number_of_machines) 

    job_availability = np.zeros(problem.number_of_jobs,dtype=int)
    worker_availability = np.zeros([problem.number_of_workers,2],dtype=int)
    worker_availability[:,0] = np.arange(problem.number_of_workers,dtype=int)
    for i, job in enumerate(sequence):
        job = int(job)
        operation = int(next_operation[job])
        next_operation[job] +=1
        #Need to convert to which machine idx in order
        selected_machine = int(machine[i])
        
        selected_worker = int(worker[i])
        
        processing_time = problem.processing_time_lookup[(job, operation, selected_machine)]
      
        machine_start_time = machine_availability[selected_machine,1]
        worker_start_time = worker_availability[selected_worker,1]
        start_time = max(
            job_availability[job], machine_start_time, worker_start_time
            )
        finish_time = start_time + processing_time
        
        worker_availability[selected_worker, 1] = finish_time
        machine_availability[selected_machine, 1] = finish_time
        job_availability[job] = finish_time
        makespan = max(makespan, finish_time)
        schedule.append({
            "job": job,
            "operation" : operation,
            "machine" : selected_machine, 
            "worker" : selected_worker,
            "start" : start_time, 
            "finish": finish_time, 
            "duration": finish_time - start_time,
            })
    
    return schedule, makespan
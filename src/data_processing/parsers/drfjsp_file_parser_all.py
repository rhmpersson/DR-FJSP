"""
Parsing functions for dataset files.
"""
from pathlib import Path

#Only jobs
def drfjsp_parse_instance(filename):
    """
    Format :)
    Header:
        num_jobs num_machines num_workers
    For each job:
        k w1 w2 etc
        # of eligible machines: (machine, processing time)
    """
    filename = Path(filename)
    with open(filename,'r') as f:
        lines=[line.strip() for line in f if line.strip()]
    num_jobs,num_machines,num_workers=map(int,lines[0].split())

    jobs={}
    job_workers={}

    line_index=1
    total_num_operations = 0
    for job_index in range(num_jobs):
        tokens=list(map(int,lines[line_index].split())) #Read eligible workers
        line_index +=1
        k=tokens[0]
        workers=tokens[1:]
        if len(workers)!=k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index]=workers
        tokens=list(map(int,lines[line_index].split()))
        line_index +=1

        index=0
        num_operations=tokens[index]
        total_num_operations+=num_operations
        index +=1
        operations={}
        for op_index in range(num_operations):
            num_machine_options=tokens[index]
            index +=1
            machine_list=[]
            for l in range(num_machine_options):
                machine=tokens[index]
                time=tokens[index+1]
                index +=2
                machine_list.append((machine,time))
            operations[op_index]=machine_list
        jobs[job_index]=operations
   
    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))
    
    label_to_index = {v: i for i, v in enumerate(unique_job_workers)}
    job_workers = {
    k: [label_to_index[x] for x in sub]
    for k, sub in job_workers.items()
    }
    
    all_machines = [machine[0] for job in jobs.values() for operation in job.values() for machine in operation]
    unique_machines = list(dict.fromkeys(all_machines))
    label_to_index = {v: i for i, v in enumerate(unique_machines)}
    jobs = {
    outer_key: {
        inner_key: [(label_to_index[machine[0]],machine[1]) for machine in operation]
        for inner_key, operation in job.items()
    }
    for outer_key, job in jobs.items()
}
    #job_workers_new = list(set(unique_job_workers))
    #Return a index_to label dictionary for converting back for use in Thorlabs
    return num_jobs,num_machines,num_workers,jobs,job_workers, total_num_operations
#Only jobs
def drfjsp_parse_converter(filename):
    """
    Format :)
    Header:
        num_jobs num_machines num_workers
    For each job:
        k w1 w2 etc
        # of eligible machines: (machine, processing time)
    """
    filename = Path(filename)
    with open(filename,'r') as f:
        lines=[line.strip() for line in f if line.strip()]
    num_jobs,num_machines,num_workers=map(int,lines[0].split())

    jobs={}
    job_workers={}
    jobs_index_to_label = {}
    line_index=1

    for job_index in range(num_jobs):
        tokens=list(map(str.strip,lines[line_index].split(","))) #Read eligible workers
        #tokens=list(map(int,lines[line_index].split())) #Read eligible workers

        line_index +=1
        k=int(tokens[0]) #Number of workers
        workers=tokens[2:] #Workers list
        if len(workers)!=k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index]=workers
        tokens=list(map(str.strip,lines[line_index].split(","))) #Operations
        line_index +=1
        jobs_index_to_label[job_index]=tokens[0]
        index=1
        num_operations=int(tokens[index])
        index +=1
        operations={}
        for op_index in range(num_operations):
            num_machine_options=int(tokens[index])
            index +=1
            machine_list=[]
            for l in range(num_machine_options):
                machine=tokens[index]
                time=int(tokens[index+1])
                index +=2
                machine_list.append((machine,time))
            operations[op_index]=machine_list
        jobs[job_index]=operations
   
    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))
    
    label_to_index_worker = {v: i for i, v in enumerate(unique_job_workers)}
    index_to_label_worker = {v: k for k, v in label_to_index_worker.items()}
    job_workers_indexed = {
    k: [label_to_index_worker[x] for x in sub]
    for k, sub in job_workers.items()
    }
    
    all_machines = [machine[0] for job in jobs.values() for operation in job.values() for machine in operation]
    unique_machines = list(dict.fromkeys(all_machines))
    label_to_index_machine = {v: i for i, v in enumerate(unique_machines)}
    index_to_label_machine = {v: k for k, v in label_to_index_machine.items()}
    jobs_indexed = {
    outer_key: {
        inner_key: [(label_to_index_machine[machine[0]],machine[1]) for machine in operation]
        for inner_key, operation in job.items()
    }
    for outer_key, job in jobs.items()
}
    
    #Return a index_to label dictionary for converting back for use in Thorlabs
    return (num_jobs,num_machines,num_workers,jobs, jobs_indexed,job_workers, 
             job_workers_indexed, label_to_index_worker, index_to_label_worker, 
             label_to_index_machine, index_to_label_machine,jobs_index_to_label)

#Both workers and jobs
def drfjsp_parse_instance_extended(filename):
    """
    Format :)
    Header:
        num_jobs num_machines num_workers
    For each job:
        k w1 w2 etc
        # of eligible machines: (machine, processing time)
    """
    filename = Path(filename)
    with open(filename,'r') as f:
        lines=[line.strip() for line in f if line.strip()]
    num_jobs,num_machines,num_workers=map(int,lines[0].split())

    jobs={}
    job_workers={}

    line_index=1

    for job_index in range(num_jobs):
        tokens=list(map(int,lines[line_index].split())) #Read eligible workers
        line_index +=1
        k=tokens[0]
        workers=tokens[1:]
        if len(workers)!=k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index]=workers
        tokens=list(map(int,lines[line_index].split()))
        line_index +=1

        index=0
        num_operations=tokens[index]
        index += 1
        operations={}
        for op_index in range(num_operations):
            num_machine_options=tokens[index]
            index += 1
            machine_list=[]
            for l in range(num_machine_options):
                machine=tokens[index]
                time=tokens[index+1]
                index += 2
                machine_list.append((machine,time))
            operations[op_index]=machine_list
        jobs[job_index]=operations
   
    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))
    
    label_to_index = {v: i for i, v in enumerate(unique_job_workers)}
    job_workers = {
    k: [label_to_index[x] for x in sub]
    for k, sub in job_workers.items()
    }
    
    all_machines = [machine[0] for job in jobs.values() for operation in job.values() for machine in operation]
    unique_machines = list(dict.fromkeys(all_machines))
    label_to_index = {v: i for i, v in enumerate(unique_machines)}
    jobs = {
    outer_key: {
        inner_key: [(label_to_index[machine[0]],machine[1]) for machine in operation]
        for inner_key, operation in job.items()
    }
    for outer_key, job in jobs.items()
}
    #job_workers_new = list(set(unique_job_workers))
    #Return a index_to label dictionary for converting back for use in Thorlabs
    return num_jobs,num_machines,num_workers,jobs,job_workers
#Both workers and jobs
def drfjsp_parse_converter_extended(filename):
    """
    Format :)
    Header:
        num_jobs num_machines num_workers
    For each job:
        k w1 w2 etc
        # of eligible machines: (machine, processing time)
    """
    filename = Path(filename)
    with open(filename,'r') as f:
        lines=[line.strip() for line in f if line.strip()]
    num_jobs,num_machines,num_workers=map(int,lines[0].split())

    jobs={}
    job_workers={}
    jobs_index_to_label = {}
    line_index=1

    for job_index in range(num_jobs):
        tokens=list(map(str.strip,lines[line_index].split(","))) #Read eligible workers
        line_index +=1
        k=int(tokens[0]) #Number of workers
        workers=tokens[2:] #Workers list
        if len(workers)!=k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index]=workers
        tokens=list(map(str.strip,lines[line_index].split(","))) #Operations
        line_index += 1
        jobs_index_to_label[job_index]=tokens[0]
        index = 1
        num_operations=int(tokens[index])
        index += 1
        operations={}
        for op_index in range(num_operations):
            num_machine_options=int(tokens[index])
            index += 1
            machine_list=[]
            for l in range(num_machine_options):
                machine=tokens[index]
                time=int(tokens[index+1])
                index += 2
                machine_list.append((machine,time))
            operations[op_index]=machine_list
        jobs[job_index]=operations
   
    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))
    
    label_to_index_worker = {v: i for i, v in enumerate(unique_job_workers)}
    index_to_label_worker = {v: k for k, v in label_to_index_worker.items()}
    job_workers_indexed = {
    k: [label_to_index_worker[x] for x in sub]
    for k, sub in job_workers.items()
    }
    
    all_machines = [machine[0] for job in jobs.values() for operation in job.values() for machine in operation]
    unique_machines = list(dict.fromkeys(all_machines))
    label_to_index_machine = {v: i for i, v in enumerate(unique_machines)}
    index_to_label_machine = {v: k for k, v in label_to_index_machine.items()}
    jobs_indexed = {
    outer_key: {
        inner_key: [(label_to_index_machine[machine[0]],machine[1]) for machine in operation]
        for inner_key, operation in job.items()
    }
    for outer_key, job in jobs.items()
}
    
    #Return a index_to label dictionary for converting back to unanonymized data.
    return (num_jobs,num_machines,num_workers,jobs, jobs_indexed,job_workers, 
             job_workers_indexed, label_to_index_worker, index_to_label_worker, 
             label_to_index_machine, index_to_label_machine,jobs_index_to_label)

def drfjsp_parse_instance_pool(filename):
    """
    Format :)
    Header:
        num_jobs num_machines num_workers
    For each job:
        k w1 w2 etc
        group, # of operations, # of eligible machines: (machine, processing time)
    """
    with open(filename, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]
    num_jobs, num_machines, num_workers = map(int, lines[0].split())

    jobs = {}
    job_workers = {}
    job_groups = {}

    line_index = 1

    for job_index in range(num_jobs):
        tokens = list(map(int, lines[line_index].split()))  # Read eligible workers
        line_index += 1
        k = tokens[0]
        workers = tokens[1:]
        if len(workers) != k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index] = workers
        tokens = list(map(int, lines[line_index].split()))
        line_index += 1

        index = 0
        group = tokens[index]        # <-- NEW: read group number
        index += 1
        job_groups[job_index] = group

        num_operations = tokens[index]
        index += 1
        operations = {}
        for op_index in range(num_operations):
            num_machine_options = tokens[index]
            index += 1
            machine_list = []
            for l in range(num_machine_options):
                machine = tokens[index]
                time = tokens[index + 1]
                index += 2
                machine_list.append((machine, time))
            operations[op_index] = machine_list
        jobs[job_index] = operations

    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))

    label_to_index = {v: i for i, v in enumerate(unique_job_workers)}
    job_workers = {
        k: [label_to_index[x] for x in sub]
        for k, sub in job_workers.items()
    }

    all_machines = [machine[0] for job in jobs.values() for operation in job.values() for machine in operation]
    unique_machines = list(dict.fromkeys(all_machines))
    label_to_index = {v: i for i, v in enumerate(unique_machines)}
    jobs = {
        outer_key: {
            inner_key: [(label_to_index[machine[0]], machine[1]) for machine in operation]
            for inner_key, operation in job.items()
        }
        for outer_key, job in jobs.items()
    }

    return num_jobs, num_machines, num_workers, jobs, job_workers, job_groups

#Read full dataset with pools and all processing times
def drfjsp_parse_instance_full(filename):
    """
    Format :)
    Header:
        num_jobs num_machines num_workers
    For each job:
        k w1 w2 etc
        group, # of operations, # of eligible machines: (machine, processing time)
    """
    with open(filename, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]
    num_jobs, num_machines, num_workers = map(int, lines[0].split())

    jobs = {}
    job_workers = {}
    job_groups = {}

    line_index = 1
    total_num_operations = 0

    for job_index in range(num_jobs):
        tokens = list(map(int, lines[line_index].split()))  # Read eligible workers
        line_index += 1
        k = tokens[0]
        workers = tokens[1:]
        if len(workers) != k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index] = workers
        tokens = list(map(int, lines[line_index].split()))
        line_index += 1

        index = 0
        pool = tokens[index]        
        index += 1
        job_groups[job_index] = pool

        num_operations = tokens[index]
        total_num_operations += num_operations
        index += 1
        operations = {}
        for op_index in range(num_operations):
            num_machine_options = tokens[index]
            index += 1
            machine_list = []
            for l in range(num_machine_options):
                machine = tokens[index]
                processing_time_human = tokens[index + 1]
                processing_time_machine =tokens[index + 2]
                setup_time =tokens[index + 3]
                transit_time =tokens[index + 4]
                queue_time = tokens[index + 5]
                time = (processing_time_human, processing_time_machine, setup_time, transit_time, queue_time)

                index += 6
                machine_list.append((machine, time))
            operations[op_index] = machine_list
        jobs[job_index] = operations

    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))

    label_to_index = {v: i for i, v in enumerate(unique_job_workers)}
    job_workers = {
        k: [label_to_index[x] for x in sub]
        for k, sub in job_workers.items()
    }

    all_machines = [machine[0] for job in jobs.values() for operation in job.values() for machine in operation]
    unique_machines = list(dict.fromkeys(all_machines))
    label_to_index = {v: i for i, v in enumerate(unique_machines)}
    jobs = {
        outer_key: {
            inner_key: [(label_to_index[machine[0]], machine[1]) for machine in operation]
            for inner_key, operation in job.items()
        }
        for outer_key, job in jobs.items()
    }

    return num_jobs, num_machines, num_workers, jobs, job_workers, job_groups, total_num_operations

def drfjsp_parse_converter_full(filename):
    """
    Format :)
    Header:
        num_jobs num_machines num_workers
    For each job:
        k w1 w2 etc
        # of eligible machines: (machine, processing time)
    """
    filename = Path(filename)
    with open(filename,'r') as f:
        lines=[line.strip() for line in f if line.strip()]
    num_jobs,num_machines,num_workers=map(int,lines[0].split())

    jobs={}
    job_workers={}
    job_groups = {}
    jobs_index_to_label = {}
    line_index=1

    for job_index in range(num_jobs):
        tokens=list(map(str.strip,lines[line_index].split(","))) #Read eligible workers
        line_index +=1
        k=int(tokens[0]) #Number of workers
        workers=tokens[2:] #Workers list
        if len(workers)!=k:
            raise ValueError(f"Worker count mismatch in job {job_index}")

        job_workers[job_index]=workers
        tokens=list(map(str.strip,lines[line_index].split(","))) #Operations
        line_index +=1
        jobs_index_to_label[job_index]=tokens[0]
        index = 0
        
        pool = tokens[index]        
        index += 1
        job_groups[job_index] = pool
        
        index+=1
        num_operations=int(tokens[index])
        index +=1
        operations={}
        
        for op_index in range(num_operations):
            num_machine_options=int(tokens[index])
            index +=1
            machine_list=[]
            for l in range(num_machine_options):
                machine = tokens[index]
                index += 1
                # processing_time_human = tokens[index + 1]
                # processing_time_machine =tokens[index + 2]
                # setup_time = tokens[index + 3]
                # transit_time =tokens[index + 4]
                # queue_time = tokens[index + 5]
                # time = (processing_time_human, processing_time_machine, setup_time, transit_time, queue_time)
                time = tuple(map(int, tokens[index].strip("()").split()))
                index += 1
                machine_list.append((machine,time))
            operations[op_index]=machine_list
        jobs[job_index]=operations
   
    all_job_workers = [x for sub in job_workers.values() for x in sub]
    unique_job_workers = list(dict.fromkeys(all_job_workers))
    
    label_to_index_worker = {v: i for i, v in enumerate(unique_job_workers)}
    index_to_label_worker = {v: k for k, v in label_to_index_worker.items()}
    job_workers_indexed = {
    k: [label_to_index_worker[x] for x in sub]
    for k, sub in job_workers.items()
    }
    
    all_machines = [machine[0] for job in jobs.values() for operation in job.values() for machine in operation]
    unique_machines = list(dict.fromkeys(all_machines))
    label_to_index_machine = {v: i for i, v in enumerate(unique_machines)}
    index_to_label_machine = {v: k for k, v in label_to_index_machine.items()}
    jobs_indexed = {
    outer_key: {
        inner_key: [(label_to_index_machine[machine[0]],machine[1]) for machine in operation]
        for inner_key, operation in job.items()
    }
    for outer_key, job in jobs.items()
}
    
    #Return a index_to label dictionary for converting back to unanonymized data
    return (num_jobs,num_machines,num_workers,jobs, jobs_indexed,job_workers, 
             job_workers_indexed, label_to_index_worker, index_to_label_worker, 
             label_to_index_machine, index_to_label_machine,jobs_index_to_label)
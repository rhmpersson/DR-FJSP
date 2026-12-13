"""
Initialization class for the population.
"""

from pymoo.core.sampling import Sampling
import numpy as np
from src.algorithms.heuristics.baseline import forward_scheduler_chromosome

class DRFJSP_Sampling(Sampling):
    def __init__(self, seed=None,prop_seed=True):
        super().__init__()
        self.seed = seed
        self.prop_seed=prop_seed
    def _do(self, problem, n_samples, **kwargs):
        
        seed = self.seed
        prop_seed = self.prop_seed

        
        X = np.zeros((n_samples, problem.n_var), dtype=int)

        sampling_start = 0
        if prop_seed == True :
            nr_seeds = n_samples // 5
        else:
            nr_seeds = 1
        if seed == True:
            X[0:nr_seeds,:] = schedule_to_chromosome(problem, 
                                            sort_key1="End date",
                                            sort_key2="Created date",
                                            sort_proc_time=None,
                                            proc_time_primary=False)
            X[nr_seeds:2*nr_seeds,:] = schedule_to_chromosome(problem, 
                                            sort_key1="End date",
                                            sort_key2="Created date",
                                            sort_proc_time="SPT",
                                            proc_time_primary=False)
            X[2*nr_seeds:3*nr_seeds,:] = schedule_to_chromosome(problem, 
                                            sort_key1=None,
                                            sort_key2=None,
                                            sort_proc_time="LPT",
                                            proc_time_primary=True)
            X[3*nr_seeds:4*nr_seeds,:] = schedule_to_chromosome(problem, 
                                            sort_key1="End date",
                                            sort_key2="Created date",
                                            sort_proc_time="SPT",
                                            proc_time_primary=True)
            sampling_start = 4*nr_seeds
        for i in range(sampling_start,n_samples):
            osc = problem.operation_vector.copy()
            np.random.shuffle(osc)
            
            mac = np.zeros(problem.number_of_mac_genes,dtype=int)
            wac = np.zeros(problem.number_of_wac_genes,dtype=int)
            next_operation = np.zeros(problem.number_of_jobs, dtype=int)
            for pos, job in enumerate(osc):
                op = next_operation[job]
                next_operation[job] += 1
                mac[pos] = np.random.choice(problem.feasible_machines[(job, op)])
                wac[pos] = np.random.choice(problem.feasible_workers[job])
            
            X[i,:] = problem.merge_chromosome(osc, mac, wac)
        return X
    
def schedule_to_chromosome(problem, sort_key1, sort_key2, sort_proc_time,proc_time_primary):
    """
    Converts a heuristc forward schedule to  chromosome from given assignments.
    """
    _, schedule = forward_scheduler_chromosome(problem,
                                    problem.due_dates,
                                    sort_key1=sort_key1,
                                    sort_key2=sort_key2,
                                    sort_proc_time=sort_proc_time,
                                    proc_time_primary=proc_time_primary)
    
    
    osc = np.zeros(problem.number_of_mac_genes,dtype=int)
    mac = np.zeros(problem.number_of_mac_genes,dtype=int)
    wac = np.zeros(problem.number_of_wac_genes,dtype=int)
    
    for i, row in enumerate(schedule):
        osc[i] = row["job"]
        mac[i] = row["machine"]
        wac[i] = row["worker"]
    chromosome = problem.merge_chromosome(osc, mac, wac)
    return chromosome
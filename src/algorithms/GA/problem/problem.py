"""
Genetic algorithm problem formulation.

Custom problem class for pymoo.
Generates a datastructure of the DRC-FJSP problem from a data file that can 
be interpreted by the developed GA.
"""

import numpy as np
import pandas as pd
from src.algorithms.GA.decoding.decoder_full import decode_full
from src.algorithms.GA.decoding.decoder_simple import decode_simple
from pymoo.core.problem import Problem
from src.data_processing.parsers.drfjsp_file_parser_all import drfjsp_parse_instance, drfjsp_parse_instance_full
from src.data_processing.parsers.file_parser_BM import parse_instance_BM


class DRFJSP_Problem(Problem):

    
    # Read data file, parse n_var
    def __init__(self,filename_indexed, dataset_type='standard_worker', objective_mode="makespan"):
        
        self.filename_indexed = filename_indexed
        self.dataset_type = dataset_type
        # Get dataset from parser.
        # Different parsers are used for each dataset type.
        if dataset_type == 'standard_worker':
            num_jobs,num_machines,num_workers,jobs,job_workers, num_operations = drfjsp_parse_instance(filename_indexed)
        elif dataset_type == 'full':
           num_jobs, num_machines, num_workers, jobs, job_workers, job_groups, num_operations = drfjsp_parse_instance_full(filename_indexed)
        elif dataset_type == 'BM' or dataset_type == 'prod_BM':
            (num_jobs,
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
            num_operations,
            due_dates) = parse_instance_BM(filename_indexed)
            self.due_dates = due_dates
            
        self.objective_mode = objective_mode

        self.number_of_jobs = num_jobs
        self.number_of_machines = num_machines
        self.number_of_workers = num_workers
        self.jobs = jobs
        self.job_workers = job_workers
        self.job_pools = job_groups
        
        self.number_of_operations = num_operations
        self.chromosome_length = 3*num_operations 
        
        self.number_of_osc_genes = self.number_of_operations
        self.number_of_mac_genes = self.number_of_operations
        self.number_of_wac_genes = self.number_of_operations
        
        self.osc_slice = slice(0, self.number_of_osc_genes)
        
        self.mac_slice = slice(
            self.number_of_osc_genes,
            self.number_of_osc_genes + self.number_of_mac_genes
        )
        
        self.wac_slice = slice(
        self.number_of_osc_genes + self.number_of_mac_genes,
        self.number_of_osc_genes + self.number_of_mac_genes + self.number_of_wac_genes
            )
        #Bounds decision variable
        lower_bounds = np.zeros(self.chromosome_length, dtype=int)
        upper_bounds = np.zeros(self.chromosome_length, dtype=int)
        
        upper_bounds[self.osc_slice] = num_jobs - 1
        upper_bounds[self.mac_slice] = num_machines - 1
        upper_bounds[self.wac_slice] = num_workers - 1
        
        # Create lookup tables.
        self.processing_time_lookup = {}
        self.feasible_machines ={}
        self.operation_vector = []
        self.feasible_workers ={}
        self.last_operation = []
        self.total_processing_time = []
        
        for j in range(self.number_of_jobs):
            self.feasible_workers[j] = list(self.job_workers[j])
            self.last_operation.append(len(jobs[j])-1) #Indexed from 0
            self.total_processing_time.append(0)

            for o in range(len(self.jobs[j])):
                self.operation_vector.append(j)
                self.feasible_machines[j,o] = []
                for m_id, pt in self.jobs[j][o]:
                    self.processing_time_lookup[(j, o, m_id)] = pt
                    proc_time = np.array(pt)
                    self.total_processing_time[j]=np.sum(proc_time)
                    self.feasible_machines[j,o].append(m_id)
        self.operation_vector = np.array(self.operation_vector)   
        
        #Initalize inherited variables.
        super().__init__(
            n_var = self.chromosome_length,
            #Start with maksspan
            n_obj = 1,
            xl = lower_bounds,
            xu = upper_bounds
        )

        self.forward_schedule = None
        
        if self.dataset_type != 'BM':
            self.due_dates = pd.DataFrame()
        self.due_times = []
        
    def set_baseline(self):
        """
        Computes a performance of a heuristic forward schedule used as baseline.
        """
        self.baseline = {
            "makespan": self.forward_schedule["makespan"],
            "C_sum": self.forward_schedule["C_sum"],
            "tardiness": self.forward_schedule["tardiness"],
            "nr_tardy_jobs": self.forward_schedule["nr_tardy_jobs"],
            "lateness": self.forward_schedule["lateness"],
            }
        
    def set_due_dates(self, due_dates,):
        self.due_dates = due_dates
    
    def get_due_time(self, date_format="date"):
        """
        Converts end of day due date into minutes depending or formats existing 
        due times to an integer list.
        """
        if date_format=="date":
            df = self.due_dates 
            min_date=df["Start date"].min()
            df["day_idx"] = (df["End date"].dt.normalize() - min_date.normalize()).dt.days
            df["due_time"] = 480 + 480*df["day_idx"]
            self.due_times = df["due_time"].astype(int).tolist()
        elif date_format=="minutes":
            self.due_times = self.due_times["End date"].astype(int).tolist()
        elif date_format == 'BM':
            self.due_times = self.due_dates["End date"].astype(int).tolist()
            
    def safe_rpd(self, value, baseline):
        """
        Compute relative percentage difference (rpd) and handle zero division.
        """
        if baseline == 0:
            return 0.0 if value == 0 else np.nan
        return 100 * (value - baseline) / baseline  
        

    def _evaluate(self, X, out, *args, **kwargs):
        """
        Computes fitness of schedule using the decoder to interpret the chromosomes.
        Relative perentage difference (rpd) is computed with the heuristic scheduler.
        """

        F = []
        makespans = []
        completion_sums = []
        tardiness = []
        nr_tardy_jobs_list = []
        lateness_list =[]
        
        makespans_rpd = []
        completion_sums_rpd = []
        tardiness_rpd = []
        nr_tardy_jobs_rpd_list = []
        lateness_diff_list = []
        
        
        for individual in X:

            sequence, machine, worker = self.split_chromosome(individual)
            if self.dataset_type == "standard_worker":
                schedule,makespan = decode_simple(self,sequence, machine, worker)
            elif self.dataset_type == "full" or self.dataset_type == 'BM' or self.dataset_type == 'prod_BM':
                schedule,metrics = decode_full(self,sequence, machine, worker)
                #violations = validate_against_ortools_semantics(schedule)

            #print_violations(violations)
            makespan = metrics["makespan"]
            C_sum = metrics["C_sum"]
            tard = metrics["tardiness"]
            nr_tardy_jobs = metrics["nr_tardy_jobs"]
            lateness = metrics["lateness"]

            makespan_rpd = self.safe_rpd(makespan, self.baseline["makespan"])
            C_sum_rpd = self.safe_rpd(C_sum, self.baseline["C_sum"])
            tard_rpd = self.safe_rpd(tard, self.baseline["tardiness"])
            nr_tardy_jobs_rpd = self.safe_rpd(nr_tardy_jobs, self.baseline["nr_tardy_jobs"])
            lateness_diff = lateness - self.baseline["lateness"]
            
            makespans.append(makespan)
            completion_sums.append(C_sum)
            tardiness.append(tard)
            nr_tardy_jobs_list.append(nr_tardy_jobs)
            lateness_list.append(lateness)
            
            makespans_rpd.append(makespan_rpd)
            completion_sums_rpd.append(C_sum_rpd)
            tardiness_rpd.append(tard_rpd)
            nr_tardy_jobs_rpd_list.append(nr_tardy_jobs_rpd)
            lateness_diff_list.append(lateness_diff)
            
            if self.objective_mode == "makespan":
                F.append(makespan)
            elif self.objective_mode ==  "completion_sum":
                F.append(C_sum)
            elif self.objective_mode == "tardiness":
                F.append(tard)
            elif self.objective_mode == "lateness":
                F.append(lateness)

                
        #Fitness
        out["F"] = np.array(F).reshape(-1, 1)
        out["makespan"] = np.array(makespans)
        out["completion_sum"] = np.array(completion_sums)
        out["tardiness"] = np.array(tardiness)
        out["nr_tardy_jobs"] = np.array(nr_tardy_jobs_list)
        out["lateness"] = np.array(lateness_list)

        out["makespan_rpd"] = np.array(makespans_rpd)
        out["completion_sum_rpd"] = np.array(completion_sums_rpd)
        out["tardiness_rpd"] = np.array(tardiness_rpd)
        out["nr_tardy_jobs_rpd"] = np.array(nr_tardy_jobs_rpd_list)
        out["lateness_rpd"] = np.array(lateness_diff_list)


    
    def split_chromosome(self, individual):
        osc = individual[self.osc_slice]
        mac = individual[self.mac_slice]
        wac = individual[self.wac_slice]
        return osc, mac, wac
    
    def merge_chromosome(self, osc,mac,wac):
        return np.concatenate([osc,mac,wac])
    
        
    def label_occurrences(self, osc):
        counts = {}
        out = []
        #For every operation in osc
        for gene in osc:
            job = int(gene) #Make sure job is int
            # Get occurence of job if first create it with occ 0
            occ = counts.get(job, 0)
            #Generate helper array
            out.append((job, occ))
            #Add occurence in dict
            counts[job] = occ + 1
            
        return out
    
    def is_assignment_feasible(self, job, occ, machine, worker):
        """
        Check whether the assignment (machine, worker) is feasible
        for the operation identified by (job, occ).
    
        Parameters
        ----------
        problem : object
            Problem instance containing eligibility data.
        job : int
            Job id.
        occ : int
            Occurrence index in OSC, interpreted as operation index.
        machine : int
            Assigned machine id.
        worker : int
            Assigned worker id.
    
        Returns
        -------
        bool
            True if assignment is feasible, False otherwise.
        """
    
        # Basic guards
        if machine < 0 or worker < 0:
            return False
    
        # Check if the machine and worker is in the original list of machines and
        # workers for the job.
        valid_machines = self.feasible_machines[(job, occ)]
        if machine not in valid_machines:
            return False
    

        valid_workers = self.feasible_workers[job]
        if worker not in valid_workers:
            return False
    
    
        return True
    
    def sample_feasible_assignment(self, job, occ):
        """
        Sample one random feasible (machine, worker) assignment for operation (job, occ).
    
        """
    
        valid_machines = self.feasible_machines[(job, occ)]
        valid_workers = self.feasible_workers[job]
    
        if len(valid_machines) == 0:
            raise ValueError(f"No feasible machine for {(job, occ)}")
        if len(valid_workers) == 0:
            raise ValueError(f"No feasible worker for {(job, occ)}")
    
        machine = valid_machines[np.random.randint(len(valid_machines))]
        worker = valid_workers[np.random.randint(len(valid_workers))]
        return machine, worker
    
    def validate_or_fix_mac_wac(self, osc, mac, wac):
        """
        Checks wheather the algorithm has assigned valid machines and workers.
        If not it resamples feasible to repair the chromosomes.
        """
        labels = self.label_occurrences(osc)
        mac_new = mac.copy()
        wac_new = wac.copy()
        n_repairs = 0
    
        for pos, (job, occ) in enumerate(labels):
            if not self.is_assignment_feasible( job, occ, int(mac_new[pos]), int(wac_new[pos])):
                mac_new[pos], wac_new[pos] = self.sample_feasible_assignment( job, occ)
                n_repairs += 1
        return mac_new, wac_new, n_repairs
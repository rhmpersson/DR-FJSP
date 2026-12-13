# -*- coding: utf-8 -*-
"""
Callback class that prints GA's progression during runtime.
Tracks fitness, metrics and metadaata during execution.
"""
from pymoo.core.callback import Callback
import numpy as np
import time

class DRFJSP_Callback(Callback):
    def __init__(self, crossover=None, mutation=None, print_every=10, printing = True):
        super().__init__()
        self.printing = printing
        self.crossover = crossover
        self.mutation = mutation
        self.print_every = print_every
        self.t0 = time.time()

        self.data["gen"] = []
        self.data["best_f"] = []
        self.data["mean_f"] = []
        self.data["std_f"] = []
        self.data["elapsed_sec"] = []
        
        self.data["best_makespan"] = []
        self.data["mean_makespan"] = []
        self.data["best_completion_sum"] = []
        self.data["mean_completion_sum"] = []
        self.data["best_tardiness"] = []
        self.data["mean_tardiness"] = []
        self.data["best_nr_tardy_jobs"] = []
        self.data["mean_nr_tardy_jobs"] = []
        self.data["best_lateness"] = []
        self.data["mean_lateness"] = []
        
        
        self.data["best_makespan_rpd"] = []
        self.data["mean_makespan_rpd"] = []
        self.data["best_completion_sum_rpd"] = []
        self.data["mean_completion_sum_rpd"] = []
        self.data["best_tardiness_rpd"] = []
        self.data["mean_tardiness_rpd"] = []
        self.data["best_nr_tardy_jobs_rpd"] = []
        self.data["mean_nr_tardy_jobs_rpd"] = []
        self.data["best_lateness_diff"] = []
        self.data["mean_lateness_diff"] = []
        

        self.data["cx_repairs_total"] = []
        self.data["cx_repairs_after_osc"] = []
        self.data["cx_repairs_after_mac"] = []
        self.data["cx_repairs_after_wac"] = []
        self.data["cx_children_repaired"] = []
        self.data["cx_realign_repaired"] = []

        self.data["mut_repairs_total"] = []
        self.data["mut_repairs_after_osc_mut"] = []
        self.data["mut_repairs_after_mac_mut"] = []
        self.data["mut_repairs_after_wac_mut"] = []
        self.data["mut_individuals_mutated"] = []
        self.data["mut_realign_repaired"] = []

    def notify(self, algorithm):
        F = algorithm.pop.get("F").flatten()
        
        makespan = algorithm.pop.get("makespan")
        completion_sum = algorithm.pop.get("completion_sum")
        tardiness = algorithm.pop.get("tardiness")
        nr_tardy_jobs = algorithm.pop.get("nr_tardy_jobs")
        lateness = algorithm.pop.get("lateness")

        
        makespan_rpd = algorithm.pop.get("makespan_rpd")
        completion_sum_rpd = algorithm.pop.get("completion_sum_rpd")
        tardiness_rpd = algorithm.pop.get("tardiness_rpd")
        nr_tardy_jobs_rpd = algorithm.pop.get("nr_tardy_jobs_rpd")
        lateness_diff = algorithm.pop.get("lateness_rpd")



        self.data["gen"].append(algorithm.n_gen)
        self.data["best_f"].append(float(np.min(F)))
        self.data["mean_f"].append(float(np.mean(F)))
        self.data["std_f"].append(float(np.std(F)))
        self.data["elapsed_sec"].append(time.time() - self.t0)
        
        if makespan is not None:
            self.data["best_makespan"].append(float(np.nanmin(makespan)))
            self.data["mean_makespan"].append(float(np.nanmean(makespan)))
        else:
            self.data["best_makespan"].append(np.nan)
            self.data["mean_makespan"].append(np.nan)
        
        if completion_sum is not None:
            self.data["best_completion_sum"].append(float(np.nanmin(completion_sum)))
            self.data["mean_completion_sum"].append(float(np.nanmean(completion_sum)))
        else:
            self.data["best_completion_sum"].append(np.nan)
            self.data["mean_completion_sum"].append(np.nan)
        if tardiness is not None:
            self.data["best_tardiness"].append(float(np.nanmin(tardiness)))
            self.data["mean_tardiness"].append(float(np.nanmean(tardiness)))
        else:
            self.data["best_tardiness"].append(np.nan)
            self.data["mean_tardiness"].append(np.nan)  
        if nr_tardy_jobs is not None:
            self.data["best_nr_tardy_jobs"].append(float(np.nanmin(nr_tardy_jobs)))
            self.data["mean_nr_tardy_jobs"].append(float(np.nanmean(nr_tardy_jobs)))
        else:
                self.data["best_nr_tardy_jobs"].append(np.nan)
                self.data["mean_nr_tardy_jobs"].append(np.nan) 
        if lateness is not None:
            self.data["best_lateness"].append(float(np.nanmin(lateness)))
            self.data["mean_lateness"].append(float(np.nanmean(lateness)))
        else:
                self.data["best_lateness"].append(np.nan)
                self.data["mean_lateness"].append(np.nan)
            
            
            
        if makespan_rpd is not None:
            self.data["best_makespan_rpd"].append(float(np.nanmin(makespan_rpd)))
            self.data["mean_makespan_rpd"].append(float(np.nanmean(makespan_rpd)))
        else:
            self.data["best_makespan_rpd"].append(np.nan)
            self.data["mean_makespan_rpd"].append(np.nan)
        
        if completion_sum_rpd is not None:
            self.data["best_completion_sum_rpd"].append(float(np.nanmin(completion_sum_rpd)))
            self.data["mean_completion_sum_rpd"].append(float(np.nanmean(completion_sum_rpd)))
        else:
            self.data["best_completion_sum_rpd"].append(np.nan)
            self.data["mean_completion_sum_rpd"].append(np.nan)

        if tardiness_rpd is not None:
            self.data["best_tardiness_rpd"].append(float(np.nanmin(tardiness_rpd)))
            self.data["mean_tardiness_rpd"].append(float(np.nanmean(tardiness_rpd)))
        else:
            self.data["best_tardiness_rpd"].append(np.nan)
            self.data["mean_tardiness_rpd"].append(np.nan)
            
        if nr_tardy_jobs_rpd is not None:
            self.data["best_nr_tardy_jobs_rpd"].append(float(np.nanmin(nr_tardy_jobs_rpd)))
            self.data["mean_nr_tardy_jobs_rpd"].append(float(np.nanmean(nr_tardy_jobs_rpd)))
        else:
            self.data["best_nr_tardy_jobs_rpd"].append(np.nan)
            self.data["mean_nr_tardy_jobs_rpd"].append(np.nan)
        if lateness_diff is not None:
            self.data["best_lateness_diff"].append(float(np.nanmin(lateness_diff)))
            self.data["mean_lateness_diff"].append(float(np.nanmean(lateness_diff)))
        else:
            self.data["best_lateness_diff"].append(np.nan)
            self.data["mean_lateness_diff"].append(np.nan)
            
        if self.crossover is not None:
            cx = self.crossover.stats
            self.data["cx_repairs_total"].append(cx["repairs_total"])
            self.data["cx_repairs_after_osc"].append(cx["repairs_after_osc"])
            self.data["cx_repairs_after_mac"].append(cx["repairs_after_mac"])
            self.data["cx_repairs_after_wac"].append(cx["repairs_after_wac"])
            self.data["cx_children_repaired"].append(cx["children_repaired"])
            self.data["cx_realign_repaired"].append(cx["realign_repair"])
            self.crossover.reset_stats()

        if self.mutation is not None:
            mut = self.mutation.stats
            self.data["mut_repairs_total"].append(mut["repairs_total"])
            self.data["mut_repairs_after_osc_mut"].append(mut["repairs_after_osc_mut"])
            self.data["mut_repairs_after_mac_mut"].append(mut["repairs_after_mac_mut"])
            self.data["mut_repairs_after_wac_mut"].append(mut["repairs_after_wac_mut"])
            self.data["mut_individuals_mutated"].append(mut["individuals_mutated"])
            self.data["mut_realign_repaired"].append(mut["realign_repair"])
            self.mutation.reset_stats()

        if (algorithm.n_gen % self.print_every == 0 or algorithm.n_gen == 1 )and self.printing:
            # Generation, fitness, repairs
            print(
                f"Gen {algorithm.n_gen:3d} | "
                f"best={self.data['best_f'][-1]:.1f} | "
                f"mean={self.data['mean_f'][-1]:.1f} | "
                f"cx_rep={self.data['cx_repairs_total'][-1]:.1f} | "
                f"mut_rep={self.data['mut_repairs_total'][-1]:.1f}"
            )
            # Monitoring 
            # Best Absolute values
            print(
                f"best_mk={self.data['best_makespan'][-1]:.1f} | "
                f"best_Csum={self.data['best_completion_sum'][-1]:.1f} | "
                f"best_tard={self.data['best_tardiness'][-1]:.1f} | "
                f"best_nr_tard_jobs={self.data['best_nr_tardy_jobs'][-1]:.1f} | "
                f"best_lateness={self.data['best_lateness'][-1]:.1f}  "
                
                )
            #Best rpd values
            print(

                f"best_mk_rpd={self.data['best_makespan_rpd'][-1]:.1f} | "
                f"best_Csum_rpd={self.data['best_completion_sum_rpd'][-1]:.1f} | "
                f"best_tard_rpd={self.data['best_tardiness_rpd'][-1]:.1f} | "
                f"best_nr_tard_jobs_rpd={self.data['best_nr_tardy_jobs_rpd'][-1]:.1f} | "
                f"best_lateness_diff={self.data['best_lateness_diff'][-1]:.1f}  "

                )
            
            #Mean values
            print(
                f"mk_rpd_mean={self.data['mean_makespan_rpd'][-1]:.1f} | "
                f"C_sum_rpd_mean={self.data['mean_completion_sum_rpd'][-1]:.1f} | "
                f"tardiness_rpd_mean={self.data['mean_tardiness_rpd'][-1]:.1f} | "
                f"nr_tard_jobs_rpd_mean={self.data['mean_nr_tardy_jobs_rpd'][-1]:.1f} | "
                f"lateness_diff_mean={self.data['mean_lateness_diff'][-1]:.1f} | "

            )
        
        
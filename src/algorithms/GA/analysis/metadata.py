# -*- coding: utf-8 -*-
"""
Created on Thu Mar 26 15:31:25 2026

@author: ex-robin.persson
"""
import pandas as pd
from src.data_processing.parsers.drfjsp_file_parser_all import drfjsp_parse_converter, drfjsp_parse_converter_full
from config import INTERIM_DIR
from src.data_processing.parsers.file_parser_BM import parse_instance_BM

class Metadata:
    def __init__(self,filename_named,dataset_type='standard_worker'):
        
        self.filename_named = filename_named
        self.dataset_type= dataset_type
        if dataset_type == 'standard_worker':
            num_jobs2,num_machines2,num_workers2,jobs_named, jobs_indexed2,job_workers2, job_workers_indexed, label_to_index_worker, index_to_label_worker,label_to_index_machine, index_to_label_machine,jobs_index_to_label = drfjsp_parse_converter(self.filename_named)
        elif dataset_type == 'full' :
            num_jobs2,num_machines2,num_workers2,jobs_named, jobs_indexed2,job_workers2, job_workers_indexed, label_to_index_worker, index_to_label_worker,label_to_index_machine, index_to_label_machine,jobs_index_to_label = drfjsp_parse_converter_full(self.filename_named)
        elif  dataset_type =='BM':
            (num_jobs2,
            num_machines2,
            num_workers2,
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
            due_dates) = parse_instance_BM(filename_named)
            
            label_to_index_worker = []
            index_to_label_worker={}
            index_to_label_machine=[]
            jobs_index_to_label=[]
            label_to_index_machine=[]
 
        self.label_to_index_worker=label_to_index_worker
        self.index_to_label_worker=index_to_label_worker 
        self.label_to_index_machine=label_to_index_machine
        self.index_to_label_machine=index_to_label_machine
        self.jobs_index_to_label=jobs_index_to_label 
        
        # Generate skill matrix from datafile instead?
#        self.skill_matrix = pd.read_excel(INTERIM_DIR / "skill_matrix_all.xlsx")
 #       self.skill_matrix = self.skill_matrix.reset_index(drop=True)
  #      self.skill_matrix = self.skill_matrix.set_index("Human resource")
        self.valid_workers = list(index_to_label_worker.values())
        #self.skill_matrix = self.skill_matrix.loc[self.valid_workers]
    
    def label_schedule(self, schedule):
        schedule_labeled = []
        
        for item in schedule:
            labeled_item = item.copy()

            if self.dataset_type != 'BM':
                labeled_item.update({
                    "label_worker": f"J{item['job']}\nO{item['operation']}\nW{item['worker']}",
                    "label_machine": f"J{item['job']}\nO{item['operation']}\nM{item['machine']}",
                    "label_worker_name": (
                        f"{self.jobs_index_to_label[item['job']]}\n"
                        f"O{item['operation']}\n"
                        f"{self.index_to_label_worker[item['worker']]}"
                    ),
                    "label_machine_name": (
                        f"{self.jobs_index_to_label[item['job']]}\n"
                        f"O{item['operation']}\n"
                        f"{self.index_to_label_machine[item['machine']]}"
                    ),
                })
                schedule_labeled.append(labeled_item)
            else:
                labeled_item.update({
                    "label_worker": f"J{item['job']}\nO{item['operation']}\nW{item['worker']}",
                    "label_machine": f"J{item['job']}\nO{item['operation']}\nM{item['machine']}",
                    "label_worker_name": (
                        f"{item['job']}\n"
                        f"O{item['operation']}\n"
                        f"{item['worker']}"
                    ),
                    "label_machine_name": (
                        f"{item['job']}\n"
                        f"O{item['operation']}\n"
                        f"{item['machine']}"
                    ),
                })
                schedule_labeled.append(labeled_item)
                
                
        return schedule_labeled
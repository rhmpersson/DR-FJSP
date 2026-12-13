"""
Class for crossover in the GA.
"""
from pymoo.core.crossover import Crossover
import numpy as np

class DRFJSP_Crossover(Crossover):
    def __init__(self,prob=0.9,mac_wac_crossover=True):
        super().__init__(2, 2) # Just to remmove error
        self.reset_stats()
        self.prob=prob
        self.mac_wac_crossover = mac_wac_crossover
    def reset_stats(self):
       self.stats = {
           "repairs_total": 0,
           "repairs_after_osc": 0,
           "repairs_after_mac": 0,
           "repairs_after_wac": 0,
           "children_repaired": 0,
           "realign_repair":0
       }
        
    # Pymoo call   
    def _do(self, problem, X, **kwargs):

        n_parents, n_matings, n_var = X.shape
        Y = np.empty_like(X)
     
        for k in range(n_matings):
           #Extract pair of parents
            parent1 = X[0, k, :]
            parent2 = X[1, k, :]
     
            # Split chromosomes
            osc1, mac1, wac1 = problem.split_chromosome(parent1)
            osc2, mac2, wac2 = problem.split_chromosome(parent2)
            number_of_operations = problem.number_of_osc_genes 
           
           
            #Perform OSC crossover, realign and feasibilty check
            osc1_c, mac1_c, wac1_c, osc2_c, mac2_c, wac2_c  = self.osc_crossover(problem,osc1,mac1,wac1,osc2,mac2,wac2,number_of_operations)
            mac1_c, wac1_c,rep1 = problem.validate_or_fix_mac_wac(osc1_c, mac1_c, wac1_c)
            mac2_c, wac2_c,rep2 = problem.validate_or_fix_mac_wac(osc2_c, mac2_c, wac2_c)
            self.stats["repairs_after_osc"] += rep1 + rep2
            self.stats["repairs_total"] += rep1 + rep2
            if rep1 > 0:
                self.stats["children_repaired"] += 1
            if rep2 > 0:
                self.stats["children_repaired"] += 1
            
           #Perform MAC crossover, realign and feasibilty check
            if self.mac_wac_crossover == True:
                 osc1_c, mac1_c, wac1_c, osc2_c, mac2_c, wac2_c = self.mac_crossover(problem,osc1_c,mac1_c,wac1_c,osc2_c,mac2_c,wac2_c,number_of_operations)
                 mac1_c, wac1_c,rep1 = problem.validate_or_fix_mac_wac(osc1_c, mac1_c, wac1_c)
                 mac2_c, wac2_c,rep2 = problem.validate_or_fix_mac_wac(osc2_c, mac2_c, wac2_c)
                 self.stats["repairs_after_mac"] += rep1 + rep2
                 self.stats["repairs_total"] += rep1 + rep2
                 if rep1 > 0:
                     self.stats["children_repaired"] += 1
                 if rep2 > 0:
                     self.stats["children_repaired"] += 1
                 #Perform WAC crossover, realign and feasibilty check
     
                 osc1_c, mac1_c, wac1_c, osc2_c, mac2_c, wac2_c  = self.wac_crossover(problem,osc1_c,mac1_c,wac1_c,osc2_c,mac2_c,wac2_c,number_of_operations)
       
                 mac1_c, wac1_c,rep1 = problem.validate_or_fix_mac_wac(osc1_c, mac1_c, wac1_c)
                 mac2_c, wac2_c,rep2 = problem.validate_or_fix_mac_wac(osc2_c, mac2_c, wac2_c)
                 self.stats["repairs_after_wac"] += rep1 + rep2
                 self.stats["repairs_total"] += rep1 + rep2
                 if rep1 > 0:
                     self.stats["children_repaired"] += 1
                 if rep2 > 0:
                     self.stats["children_repaired"] += 1
            # Merge once
            child1 = problem.merge_chromosome(osc1_c, mac1_c, wac1_c)
            child2 = problem.merge_chromosome(osc2_c, mac2_c, wac2_c)
            #Store children to population
            Y[0, k, :] = child1
            Y[1, k, :] = child2
        
        return Y
    
    def osc_crossover(self,problem,osc1,mac1,wac1,osc2,mac2,wac2,number_of_operations):
        # OSC crossover . Use index array to swap
        # Divide operations in parents into two sets randomly for p1 &p2
        # p1 -> j11, j12, p2 -> j21, j22
        
        #Parent 1
        idx = np.arange(number_of_operations) # Shuffle positions
        split_pos = np.random.randint(1,number_of_operations) 
        np.random.shuffle(idx)
        
        # Divide parent 1 in subsets, keep track of original indices in parent
        j11_select = np.sort(idx[:split_pos])
        j11 = osc1[j11_select]
        
        #Parent 2
        # Divide parent 2 in subsets, keep track of original indices in parent
        j21_select = np.sort(idx[:split_pos])
        j21 = osc2[j21_select]
        
        
        # Create OSC children
        # Child 1
        # Let offspring 1 inheriht j11 and keep original pos unchnaged
        osc_child1 = -np.ones(number_of_operations, dtype=int)
        mac_child1 = -np.ones(number_of_operations, dtype=int)
        wac_child1 = -np.ones(number_of_operations, dtype=int)
        
        #Which parent child got gene from
        src_parent_child1 = -np.ones(number_of_operations, dtype=int)   # 1 or 2
        #Which index in parent did child inherit gene from
        src_index_child1  = -np.ones(number_of_operations, dtype=int)   # original index in that parent
        
        osc_child1[j11_select] = osc1[j11_select]
        src_parent_child1[j11_select] = 1
        src_index_child1[j11_select] = j11_select
        mac_child1[j11_select] = mac1[j11_select]
        wac_child1[j11_select] = wac1[j11_select]
        
        #Remove genes that exists in both  parent 2 and offspring 1
        #Fill offspring 1 with genes left in parent 2, keep original order
        remaining, idx_remaining = self.remove_job_multiset(problem, osc2, j11)
        empty_positions = np.where(osc_child1 == -1)[0]
        assert len(empty_positions) == len(idx_remaining)

        osc_child1[empty_positions] = remaining
        src_parent_child1[empty_positions] = 2
        src_index_child1[empty_positions] = idx_remaining

        mac_child1, wac_child1 = self.realign_assignments_by_label(
            problem,
            source_osc=osc1,
            target_osc=osc_child1,
            source_mac=mac1,
            source_wac=wac1,
        )
    
        #Child 2
        #Let offspring 2 inheriht j21 and keep original pos unchnaged
        osc_child2 = -np.ones(number_of_operations, dtype=int)
        mac_child2 = -np.ones(number_of_operations, dtype=int)
        wac_child2 = -np.ones(number_of_operations, dtype=int)
        
        #Which parent child got gene from
        src_parent_child2 = -np.ones(number_of_operations, dtype=int)   # 1 or 2
        #Which index in parent did child inherit gene from
        src_index_child2  = -np.ones(number_of_operations, dtype=int)   # original index in that parent
        
        osc_child2[j21_select] = osc2[j21_select]
        src_parent_child2[j21_select] = 2
        src_index_child2[j21_select] = j21_select
        
        mac_child2[j21_select] = mac2[j21_select]
        wac_child2[j21_select] = wac2[j21_select]
        
        remaining, idx_remaining = self.remove_job_multiset(problem, osc1, j21)
        empty_positions = np.where(osc_child2 == -1)[0]
        assert len(empty_positions) == len(idx_remaining)

        osc_child2[empty_positions] = remaining
        src_parent_child2[empty_positions] = 1
        src_index_child2[empty_positions] = idx_remaining
        mac_child2, wac_child2 = self.realign_assignments_by_label(
    problem,
    source_osc=osc2,
    target_osc=osc_child2,
    source_mac=mac2,
    source_wac=wac2,
)
        
        
        
        
        return osc_child1,mac_child1,wac_child1,osc_child2,mac_child2,wac_child2
        
    
    def remove_job_multiset(self, problem, parent,j):
        """
        Remove a multiset of job occurrences from a parent chromosome.

        The first occurrences of each job are removed according to
        their multiplicity in j. The relative order of the remaining
        genes is preserved.
        """
        #Count which genes and how many to remove in child
        counts_to_remove = np.zeros(problem.number_of_jobs,dtype=int)
        for gene in j:
            counts_to_remove[int(gene)]+=1
        
        kept_in_parent = []
        idx_kept_in_parent = []
        #Loop over genes and skip genes to remove
        #When genes have been skiped keep remaining
        for idx, gene in enumerate(parent):
            gene = int(gene)
            if counts_to_remove[gene]>0:
                counts_to_remove[gene]-=1
            else:
                kept_in_parent.append(gene)
                idx_kept_in_parent.append(idx)
        return np.array(kept_in_parent,dtype=int), np.array(idx_kept_in_parent,dtype=int)
    

    
    def realign_mac_wac_to_child_osc(
        self,
        problem,
        osc_child,
        mac_child,
        wac_child,
        src_parent_child,
        src_index_child,
        osc1,
        osc2,
    ):
        """
        Rearranges MAC and WAC chromosomes to match the inherited OSC chromosome.

        """
        #Contains job/op in parents with occurence (job_id, occ)
        parent1_labels = problem.label_occurrences(osc1)
        parent2_labels = problem.label_occurrences(osc2)
        #Contains job/op in child with occurence (job_id, occ)
    
        #Create new mac and wac to be realigned with feasable assignments
        mac_new = np.full_like(mac_child, -1)
        wac_new = np.full_like(wac_child, -1)
        
        #For each job
        for job in range(problem.number_of_jobs):
            # Return indices where osc_child has job
            # osc_child == job is a boolean array
            # np where returns indices where True
            child_pos = np.where(osc_child == job)[0]
            
            #If child does not contain job move on
            #!!! Would this ever be true
            if len(child_pos) == 0:
                continue
    
            # collect inherited assignment items for this job
            items = []
            # For the positions in child of the job
            for occ, pos in enumerate(child_pos):
                # Get which parent and which index child inherited from
                src_parent = src_parent_child[pos]
                src_idx = src_index_child[pos]
                
                # Access tuple with occurence 
                if src_parent == 1:
                    src_label = parent1_labels[src_idx]
                else:
                    src_label = parent2_labels[src_idx]
                # For every job and occurence we make a dict keeping track 
                items.append({
                    "src_label": src_label, # (job,occ)
                    "machine": mac_child[pos], #machine assigned in child
                    "worker": wac_child[pos], #Worker assigned in child
                    "child_pos" : pos,
                    "parent_pos": src_idx,
                    "index" : occ
                })
    
            # Rematch items to child occurrences here
            # We have a list of dict for the job containing occ machine, worker
            # We want to check if an occ has moved before a smaller occ
            # If thats the case reorder mac and wac
            # Return sorted items after src label, occ nan d returnindices in original array
            # If same order as original do northing
            # If different order reorder wac and mac
            # For each pos_unsorted in unsorted list assign mac_new[pos_unsorted]=mac[child_pos_sorted]
            items_sorted = sorted(items, key=lambda d: d["src_label"][1])
            for occ, item in enumerate(items_sorted):
                pos = child_pos[occ]
                mac_new[pos] = item["machine"]
                wac_new[pos] = item["worker"]
                machine = item["machine"]
                worker = item["worker"]
                
                if not problem.is_assignment_feasible(job, occ, machine, worker):
                    machine, worker = problem.sample_feasible_assignment(job, occ)
                    mac_new[pos] = machine
                    wac_new[pos] = worker
                    self.stats["realign_repair"]+=1
                        
        
        return mac_new, wac_new
    
    def realign_assignments_by_label(
        self,
        problem,
        source_osc,
        target_osc,
        source_mac,
        source_wac,
    ):
        """
        Move MAC/WAC assignments from source_osc to target_osc
        by matching operation identity (job, occurrence).
        """
        
        source_labels = problem.label_occurrences(source_osc)
        target_labels = problem.label_occurrences(target_osc)
        
        #Dictionary containing labled (job,occ) -> mac/wac assignment in parent
        assignment_by_label = {
            label: (int(source_mac[pos]), int(source_wac[pos]))
            for pos, label in enumerate(source_labels)
        }
    
        mac_new = np.full_like(source_mac, -1)
        wac_new = np.full_like(source_wac, -1)
    
        for pos, label in enumerate(target_labels):
            job, occ = label
            machine, worker = assignment_by_label[label]
    
            if not problem.is_assignment_feasible(job, occ, machine, worker):
                machine, worker = problem.sample_feasible_assignment(job, occ)
                print("SOURCE INFEASIBLE")
                print("pos:", pos)
                print("label:", label)
                print("machine:", machine)
                print("worker:", worker)
                raise ValueError("Source parent contains infeasible assignment")
                self.stats["realign_repair"]+=1

    
            mac_new[pos] = machine
            wac_new[pos] = worker
    
        return mac_new, wac_new
    
    def mac_crossover(self,problem,osc1,mac1,wac1,osc2,mac2,wac2,number_of_operations):
        #Generate two cildren identical to parents
        mac1_child = mac1.copy()
        mac2_child = mac2.copy()
        wac1_child = wac1.copy()
        wac2_child = wac2.copy()
        
        #Random vector of 0,1
        mask = np.random.randint(0, 2, size=number_of_operations).astype(bool)
        #Select positions to swap
        tmp1 = mac1_child[mask]
        tmp2 = mac2_child[mask]
        
        mac1_child[mask] = tmp2
        mac2_child[mask] = tmp1
        
        #Realign WAC to keep as much feasiblity as possible
        tmp1 = wac1_child[mask].copy()
        tmp2 = wac2_child[mask].copy()
        
        wac1_child[mask] = tmp2
        wac2_child[mask] = tmp1

        return osc1,mac1_child,wac1_child,osc2,mac2_child,wac2_child
    
    
    def wac_crossover(self,problem,osc1,mac1,wac1,osc2,mac2,wac2,number_of_operations):
        # Copy parents
        wac1_child = wac1.copy()
        wac2_child = wac2.copy()
    
        # Choose two crossover points
        cut1, cut2 = sorted(np.random.choice(np.arange(number_of_operations), size=2, replace=False))
    
        # Swap segment between cut points
        tmp1 = wac1_child[cut1:cut2].copy()
        tmp2 = wac2_child[cut1:cut2].copy()
    
        wac1_child[cut1:cut2] = tmp2
        wac2_child[cut1:cut2] = tmp1
    
        return osc1, mac1, wac1_child, osc2, mac2, wac2_child
        

    

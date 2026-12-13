from pymoo.core.mutation import Mutation
import numpy as np

class DRFJSP_Mutation(Mutation):
    def __init__(self,prob=0.05,osc_prob=0.05, mac_prob=0.05, wac_prob=0.05):
        super().__init__()
        self.prob = prob
        self.osc_prob = osc_prob
        self.mac_prob = mac_prob
        self.wac_prob = wac_prob
        
        self.reset_stats()

    def reset_stats(self):
        self.stats = {
            "repairs_total": 0,
            "repairs_after_osc_mut": 0,
            "repairs_after_mac_mut": 0,
            "repairs_after_wac_mut": 0,
            "individuals_mutated": 0,
            "realign_repair" : 0,
        }

    def _do(self, problem, X, **kwargs):
        #Perform mutation for OSC, MAC, WAC
        X_mut = X.copy()

        for i in range(X.shape[0]):   # each individual
  
            
            if  np.random.rand() < self.prob:
                mutate_osc, mutate_mac, mutate_wac = (False,False,False)
                
                while not (mutate_osc or   mutate_mac or  mutate_wac):
                    mutate_osc =  np.random.rand() < self.osc_prob
                    mutate_mac = np.random.rand() < self.mac_prob
                    mutate_wac = np.random.rand() < self.wac_prob
                    
                self.stats["individuals_mutated"] += 1
                individual = X_mut[i]
                number_of_operations = problem.number_of_osc_genes
                osc, mac, wac = problem.split_chromosome(individual)
                if mutate_osc:
                    osc, mac, wac = self.osc_mutation(problem,osc,mac,wac,number_of_operations)
                    mac, wac, rep = problem.validate_or_fix_mac_wac(osc, mac, wac)
                    self.stats["repairs_after_osc_mut"] += rep
                    self.stats["repairs_total"] += rep
                osc_label = problem.label_occurrences(osc)
                if mutate_mac:
                 
                    mac = self.mac_mutation(problem,osc, osc_label,mac,wac, number_of_operations)
                    mac, wac, rep = problem.validate_or_fix_mac_wac(osc, mac, wac)
                    self.stats["repairs_after_mac_mut"] += rep
                    self.stats["repairs_total"] += rep
                if mutate_wac:  
                    wac = self.wac_mutation(problem,osc, osc_label,mac,wac, number_of_operations)
                    mac, wac, rep = problem.validate_or_fix_mac_wac(osc, mac, wac)
                    self.stats["repairs_after_wac_mut"] += rep
                    self.stats["repairs_total"] += rep
                X_mut[i] =  problem.merge_chromosome(osc,mac,wac)
        return X_mut
    
    def osc_mutation(self,problem,osc,mac,wac,number_of_operations):
        gene1_idx = -1 
        gene2_idx = -1 
        osc_new = osc.copy()

        while gene1_idx == gene2_idx:
            gene1_idx = np.random.randint(0, number_of_operations, size=None)
            gene2_idx = np.random.randint(0, number_of_operations, size=None)
        

        osc_new[gene1_idx] = osc[gene2_idx]
        osc_new[gene2_idx] = osc[gene1_idx]
        
        mac_new, wac_new = self.realign_mac_wac_to_osc(
            problem,
            osc,
            osc_new,
            mac,
            wac,
            gene1_idx,
            gene2_idx
        )

        return osc_new, mac_new, wac_new
    
    def realign_mac_wac_to_osc(
        self,
        problem,
        osc_old,
        osc_new,
        mac,
        wac,
        gene1_idx,
        gene2_idx
    ):
        """
        Realign MAC/WAC after an OSC swap mutation.
    
        The OSC mutation swaps two positions in the sequence. That can change the
        occurrence-based operation identity (job, occ) not only at the swapped
        indices, but also for positions in between. Therefore, we:
    
        1. copy MAC/WAC
        2. swap MAC/WAC at the same two positions
        3. compare old vs new occurrence labels for all positions
        4. validate assignments for every position whose operation identity changed
        5. resample only if the inherited assignment is infeasible
    
        Parameters
        ----------
        problem : DRFJSP_Problem
        osc_old : np.ndarray
            Sequence before swap mutation.
        osc_new : np.ndarray
            Sequence after swap mutation.
        mac : np.ndarray
            Machine assignment vector before realignment.
        wac : np.ndarray
            Worker assignment vector before realignment.
        gene1_idx : int
            First swapped position.
        gene2_idx : int
            Second swapped position.
    
        Returns
        -------
        mac_new : np.ndarray
        wac_new : np.ndarray
        """

        # Start from current assignments
        mac_new = mac.copy()
        wac_new = wac.copy()
    
        # Swap assignments together with the swapped OSC genes
        mac_new[gene1_idx], mac_new[gene2_idx] = mac_new[gene2_idx], mac_new[gene1_idx]
        wac_new[gene1_idx], wac_new[gene2_idx] = wac_new[gene2_idx], wac_new[gene1_idx]
    
        # Compute operation identities before and after OSC mutation
        old_labels = problem.label_occurrences(osc_old)
        new_labels = problem.label_occurrences(osc_new)
    
        # Validate all positions whose (job, occ) identity changed
        for pos, (old_lab, new_lab) in enumerate(zip(old_labels, new_labels)):
            if old_lab != new_lab:
                job, occ = new_lab
                machine = int(mac_new[pos])
                worker = int(wac_new[pos])
    
                if not problem.is_assignment_feasible(job, occ, machine, worker):
                    machine, worker = problem.sample_feasible_assignment(job, occ)
                    mac_new[pos] = machine
                    wac_new[pos] = worker
                    self.stats['realign_repair']+=1

        return mac_new, wac_new
    
    
    # def realign_mac_wac_to_osc(
    #     self,
    #     problem,
    #     osc_old,
    #     osc_new,
    #     mac,
    #     wac,
    #     gene1_idx,
    #     gene2_idx
    # ):
    #     #Contains job/op in old osc with occurence (job_id, occ)
    #     #osc_labels = self.label_occurrences(osc_old)

    #     #Create new mac and wac to be realigned with feasable assignments
    #     mac_new = mac.copy()
    #     wac_new = wac.copy()
        
    #     # Swap the assignments together with the swapped OSC genes
    #     mac_new[gene1_idx], mac_new[gene2_idx] = mac_new[gene2_idx], mac_new[gene1_idx]
    #     wac_new[gene1_idx], wac_new[gene2_idx] = wac_new[gene2_idx], wac_new[gene1_idx]
    
    #     # Label new OSC after mutation
    #     osc_new_labels = problem.label_occurrences(osc_new)
    
    #     # Validate only the affected positions
    #     for pos in (gene1_idx, gene2_idx):
    #         job, occ = osc_new_labels[pos]
    #         machine = mac_new[pos]
    #         worker = wac_new[pos]        

    #         job, new_occ = osc_new_labels[pos]
    #         if not problem.is_assignment_feasible( job, occ, machine, worker):
    #             machine, worker = problem.sample_feasible_assignment(job, occ)
    #             mac_new[pos] = machine
    #             wac_new[pos] = worker
                
    #     old_labels = problem.label_occurrences(osc_old)
    #     new_labels = problem.label_occurrences(osc_new)
        
    #     for pos, (old_lab, new_lab) in enumerate(zip(old_labels, new_labels)):
    #         if old_lab != new_lab:
    #             job, occ = new_lab
    #     if not problem.is_assignment_feasible(job, occ, mac_new[pos], wac_new[pos]):
    #         mac_new[pos], wac_new[pos] = problem.sample_feasible_assignment(job, occ)
    #     return mac_new, wac_new
                    
    def mac_mutation(self,problem,osc, osc_label,mac,wac, number_of_operations):
        mac_new = mac.copy()
        mut_rate = np.random.rand()
        number_of_mut_genes = int(mut_rate*problem.number_of_mac_genes)
        if  mut_rate < self.mac_prob:
            for g in range(number_of_mut_genes):
                selected_gene_idx = np.random.randint(0, number_of_operations, size=None)
                job = osc_label[selected_gene_idx][0]
                occ = osc_label[selected_gene_idx][1]
                machine, _ = problem.sample_feasible_assignment(job, occ)
                mac_new[selected_gene_idx] = machine
        
        return mac_new
    
    def wac_mutation(self,problem,osc, osc_label,mac,wac, number_of_operations):
        mut_rate = np.random.rand()
        number_of_mut_genes = int(mut_rate*problem.number_of_mac_genes)
        wac_new = wac.copy()
        if  mut_rate < self.mac_prob:
            for g in range(number_of_mut_genes):
                selected_gene_idx = np.random.randint(0, number_of_operations, size=None)
                job = osc_label[selected_gene_idx][0]
                occ = osc_label[selected_gene_idx][1]
                _, worker = problem.sample_feasible_assignment( job, occ)
                wac_new[selected_gene_idx] = worker
        return wac_new
    
    #Prototype function
    def mac_wac_mutation(self,problem,osc, osc_label,mac,wac):
        mac_new = mac.copy()
        wac_new = wac.copy()
        for idx in range(problem.n_seq_genes):
            mutate_mac = np.random.rand() < self.mac_prob
            mutate_wac = np.random.rand() < self.wac_prob
            if mutate_mac or mutate_wac:

                #idx = np.arange(0,len(osc))
                #mut_idx = np.random.choice(idx)
                mut_idx = idx
                job = osc_label[mut_idx][0]
                occ = osc_label[mut_idx][1]
        
                machine, worker = problem.sample_feasible_assignment(job, occ)
                if mutate_mac:
                    mac_new[mut_idx] = machine
                if mutate_wac:
                    wac_new[mut_idx] = worker
        
        return mac_new, wac_new
    
     

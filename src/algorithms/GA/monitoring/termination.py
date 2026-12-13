# -*- coding: utf-8 -*-
"""
Implements  termination criteria based on time, number of generations and 
generations without improvement.
"""

import time
import numpy as np
from pymoo.core.termination import Termination


class TimeOrNoImprovementTermination(Termination):
    def __init__(self, max_seconds=None, max_gen=None, patience=50, min_delta=1.0, debug=False):
        super().__init__()
        self.max_seconds = max_seconds
        self.max_gen = max_gen
        self.patience = patience
        self.min_delta = min_delta
        self.debug = debug

        self.start_time = time.time()
        self.best_f = np.inf
        self.last_improvement_gen = 0
        self.reason = None

    def _update(self, algorithm):
        #print("TERMINATION CHECK", algorithm.n_gen)
        gen = algorithm.n_gen
        elapsed = time.time() - self.start_time

        F = algorithm.pop.get("F")
        current_best = float(np.min(F))

        if current_best < self.best_f - self.min_delta:
            self.best_f = current_best
            self.last_improvement_gen = gen

        no_improvement_for = gen - self.last_improvement_gen

        if self.debug:
            print(
                f"gen={gen}, best={current_best:.4f}, "
                f"global_best={self.best_f:.4f}, "
                f"no_improv={no_improvement_for}, "
                f"elapsed={elapsed:.1f}s"
            )

        if self.max_seconds is not None and elapsed >= self.max_seconds:
            self.reason = "time"
            return 1.0

        if self.max_gen is not None and gen >= self.max_gen:
            self.reason = "max_gen"
            return 1.0

        if no_improvement_for >= self.patience:
            self.reason = "no_improvement"
            return 1.0

        return 0.0
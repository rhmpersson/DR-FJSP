import numpy as np
from pymoo.core.duplicate import ElementwiseDuplicateElimination

class DRFJSP_DuplicateElimination(ElementwiseDuplicateElimination):

    def is_equal(self, a, b):
        #Chhromosome are equal if all elements in OSC, MAC,and WAC are equal
        #Use numpy operator retrun True/False
        equal = np.array_equal(a.X, b.X, equal_nan=False)
        return equal
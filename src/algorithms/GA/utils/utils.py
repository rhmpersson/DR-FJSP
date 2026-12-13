"""
Utility functions for printing, file and path haandling
"""
from config import PROCESSED_FULL_DIR, PROCESSED_STANDARD_WORKER_DIR
from config import BENCHMARK_DATA_DIR, PROD_DATA_DIR

def my_callback(algorithm):
    """
    Simple caaallback function for GA printing the best fitness.
    """
    if algorithm.n_gen % 10 == 0:
        best = algorithm.opt[0]
        print(f"Gen {algorithm.n_gen}: Best = {best.F[0]}")
        


def get_dataset_paths(dataset_type, filename=""):
    """
    The project contains different types of datasets with different file structure.
    This function constructs the full path and filename based on a dataset type 
    tag and filename.
    """
    if dataset_type == "standard_worker":
        base = PROCESSED_STANDARD_WORKER_DIR
    elif dataset_type == "full":
        base = PROCESSED_FULL_DIR
    elif dataset_type == "prod_BM":
        base = PROD_DATA_DIR
    elif dataset_type == "BM" :
        base = BENCHMARK_DATA_DIR
        filename_indexed = base / f"{filename}"
        filename_named = base / f"{filename}"
        filename_prop = base / f"{filename}"
        return (filename_indexed, filename_named, filename_prop)

    else:
        raise ValueError(f"Unknown dataset_type: {dataset_type}")
    
    filename_indexed = base / f"{filename}_indexed.txt"
    filename_named = base / f"{filename}_named.txt"
    filename_prop = base / f"{filename}_due_dates.txt"
    return (filename_indexed, filename_named, filename_prop)

def file_list(dataset_type, list_of_files):
    """
    Returns a list of file paths given a list of filenames.
    """
    instances = []
    for file in list_of_files:
        instance = get_dataset_paths(dataset_type, file)
        instances.append(instance)
    return instances
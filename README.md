# Dual-Resource Flexible Job Shop Scheduling

## Overview

This repository contains scheduling algorithms and experimental tools developed as part of a Master's thesis in Complex Adaptive Systems and Systems, Control and Mechatronics at Chalmers University of Technology.

The research investigates scheduling methods for manual manufacturing environments characterized by multi-skilled workers, flexible machine assignments and shared production resources.

The scheduling problem is formulated as a Dual-Resource Flexible Job Shop Scheduling Problem (DR-FJSP).

## Problem Description

The scheduling environment incorporates:

- Fixed operation sequences.
- Flexible machine assignments.
- Multi-skilled workforce assignments.
- Worker and machine resource constraints.
- Worker-dependent and machine-dependent operations.
- Operation precedence constraints.
- Resource availability constraints.
- Setup and cleaning times.

The implemented scheduling methods are evaluated with respect to solution quality, computational performance and scalability.

## Implemented Algorithms

| Method | Implementation |
|---|---|
| Genetic Algorithm | Python / pymoo |
| Constraint Programming | Google OR-Tools CP-SAT |
| Mixed Integer Linear Programming | Gurobi |
| SMT-based Optimization | Z3 |
| Baseline Heuristic | Python |

Separate solver implementations are provided for generarted benchmark instances and industrial scheduling problems.

## Project Structure

```text
repository/
├── data/
│   ├── benchmark/
│   └── README.md
│
├── results/
│
├── src/
│   ├── algorithms/
│   │   ├── GA/
│   │   ├── heuristics/
│   │   ├── solvers/
│   │   │   ├── benchmark_solvers/
│   │   │   └── production_solvers/
│   │   └── plotters/
│   │
│   └── data_processing/
│       └── parsers/
│
├── config.py
├── run_benchmark_ga.py
├── requirements.txt
├── README.md
├── LICENSE
└── .gitignore
```

## Installation

### Requirements

- Python 3.11.14
- NumPy
- SciPy
- pandas
- pymoo
- Matplotlib
- OR-Tools
- Gurobi
- Z3

Some solver implementations may require additional dependencies or software licenses.


## Configuration

Project paths and directory definitions are centralized in config.py. The function ensure_directories() creates the required directory structure.

Algorithm-specific parameters are defined within the corresponding algorithm and experiment modules.

Generated results are stored locally under results/ and are excluded from version control.
## Usage

All commands should be executed from the repository root.

### Genetic Algorithm

```bash
python -m src.algorithms.GA.core.ga_main
```

Runs the genetic algorithm for a single instance. Configure the input file, dataset type and algorithm parameters before execution.

```bash
python -m src.algorithms.GA.experiments.BM_run_robust
```

Runs the genetic algorithm on multiple benchmark instances. Intermediate results are saved to facilitate recovery from interrupted experiments.

Algorithm parameters are configured in run_ga_benchmark() in experiment_runner.py.

```bash
python -m src.algorithms.GA.experiments.BM_run_robust_greedy
```
Runs the baseline heuristic on multiple benchmark instances.

### Benchmark Solvers
```bash
python -m src.algorithms.solvers.benchmark_solvers.multi_instance
```
Runs the configured solver on multiple benchmark instances. Configure the dataset path and solver settings before execution.
### Production Solvers
```bash
python -m src.algorithms.solvers.production_solvers.production_solver_run
```
Runs the OR-Tools implementation on an industrial production dataset. The required industrial datasets are not included in the repository.

### Parameter Search

```bash
python -m src.algorithms.GA.experiments.run_parameter_search

```
Performs a parameter search for the genetic algorithm on selected instances.

### Result Analysis
```bash
python -m src.algorithms.GA.data_analysis.parameter_analysis_interaction
```
Generates boxplots and convergence curves for parameter interaction analysis.

```bash
python -m src.algorithms.GA.data_analysis.sensitivity_analysis
```

Performs an analysis of variance (ANOVA) to investigate the relative importance of algorithm parameters.



## Data Availability

The repository includes synthetic benchmark instances for evaluating and comparing scheduling algorithms.

Original industrial production datasets are excluded from the public repository due to commercial confidentiality considerations.

The provided synthetic instances allow the algorithms to be executed and evaluated independently. However, the exact numerical results obtained from the industrial case study cannot be reproduced without access to the original datasets.

The instance format is documented in `data/README.md`.


## Publication

This repository accompanies the following research:

**[Article title]**

[Authors]

[Journal, publication year and DOI]

## Citation

If you use this repository in your research, please cite:

```bibtex
@mastersthesis{andreasson2026scheduling,
    author  = {Andreasson, Jacob and Persson, Robin},
    title   = {Optimal and Suboptimal Scheduling of the
               Dual Resource Job Shop Problem with
               Multi-Skilled Workforce},
    school  = {Chalmers University of Technology},
    year    = {2026},
    address = {Gothenburg, Sweden},
    type    = {Master's thesis},
    url     = {https://odr.chalmers.se/server/api/core/bitstreams/ae2dfd8d-391b-41c9-a53e-6e4e11cf56ba/content}
}
```

## Authors

- Jacob Andreasson
- Robin Persson

Chalmers University of Technology, Gothenburg, Sweden.

## Acknowledgements

This work was carried out at Chalmers University of Technology in collaboration with Thorlabs Sweden AB.

The authors gratefully acknowledge Thorlabs Sweden AB for providing access to industrial production data, manufacturing expertise, and valuable insights into practical production scheduling challenges.

The authors also thank their academic supervisor, Sabino Roselli, and examiner, Martin Fabian, for their guidance, constructive feedback, and support throughout the research project.

## License

This project is distributed under the terms specified in the `LICENSE` file.

Third-party software and dependencies remain subject to their respective licenses.
\# Benchmark Datasets



\## Overview



This directory contains synthetic benchmark instances for the Dual-Resource Flexible Job Shop Scheduling Problem (DR-FJSP).



The instances are used to evaluate and compare the scheduling algorithms implemented in this repository.



\## Instance Format



The instances are stored as plain text files containing numerical resource identifiers, operation sequences, resource eligibility and processing times.



The first line specifies the number of jobs, machines and workers:



```text

num\_jobs num\_machines num\_workers

```



Each job is represented by two lines:



\- \*\*Worker eligibility:\*\* The number of eligible workers, followed by their identifiers.

\- \*\*Operation information:\*\* The job group identifier and number of operations, followed by the following information for each operation:

&#x20;   - Operation type.

&#x20;   - Number of eligible machines.

&#x20;   - Machine identifier and five time parameters for each eligible machine.



\### Operation Types



| Identifier | Description |

|---|---|

| `BW` | Requires both a worker and a machine |

| `W` | Requires only a worker |

| `M` | Requires only a machine |



\### Machine Parameters



Each eligible machine is represented by six numerical values:



```text

machine\_id p\_human p\_machine setup transit queue

```



| Parameter | Description |

|---|---|

| `machine\_id` | Machine identifier |

| `p\_human` | Human processing time |

| `p\_machine` | Machine processing time |

| `setup` | Setup time |

| `transit` | Transit time |

| `queue` | Queue time |



\### Example



```text

3 5 1 3

1 1 BW 3 4 91 24 0 0 0 1 41 63 0 0 0 3 71 39 0 0 0

```



This example represents a job belonging to group 1 with one operation:



\- Eligible workers: 5, 1 and 3.

\- Operation type: `BW`.

\- Eligible machines: 4, 1 and 3.



| Machine | Human | Machine | Setup | Transit | Queue |

|---|---:|---:|---:|---:|---:|

| 4 | 91 | 24 | 0 | 0 | 0 |

| 1 | 41 | 63 | 0 | 0 | 0 |

| 3 | 71 | 39 | 0 | 0 | 0 |



\## Reading the Instances



The corresponding parsers are located in `src/data\_processing/parsers/`.



Worker and machine identifiers are normalized to zero-based indices during parsing.



For further details regarding the mathematical formulation and benchmark generation methodology, refer to the Master's thesis cited in the main repository README.



\## Data Availability



All instances provided in this repository are synthetic. Original industrial production datasets are excluded due to commercial confidentiality considerations.


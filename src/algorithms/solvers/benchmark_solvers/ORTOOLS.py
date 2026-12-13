from ortools.sat.python import cp_model
from src.data_processing.parsers.file_parser import parse_instance_BM
from src.algorithms.solvers.benchmark_solvers.COMPUTE_G import compute_g

def DRFJSP_ORTOOLS(instance):
    (num_jobs,num_machines,num_workers,jobs,job_workers,
     job_groups,op_types,pt_human,pt_machine,setup_time,transit_time,queue_time,
     total_num_operations,_)=parse_instance_BM(instance)

    machines=list(range(num_machines))
    workers=list(range(num_workers))
    operations=[(j,i) for j in jobs for i in jobs[j]]

    #Constants
    G=compute_g(pt_human,pt_machine)

    worker_setup_time = 10
    machine_setup_time = 20
    cleaning_time=30


    model=cp_model.CpModel()

    #Variables - using interval variables

    t={}
    T={}
    dur={}
    y={}
    z={}

    machine_intervals={} #(j,i,m) ==> Interval
    worker_intervals={}

    for (j,i) in operations:
        t[j,i]=model.new_int_var(0,G,f"t_{j}_{i}")
        T[j,i]=model.new_int_var(0,G,f"T_{j}_{i}")
        dur[j,i]=model.new_int_var(0,G,f"duration_{j}_{i}")


    #Machine intervals and machine bool
        for (m,p) in jobs[j][i]:
            y[j,i,m]=model.new_bool_var(f"y_{j}_{i}_{m}")
            machine_intervals[j,i,m]=model.new_optional_interval_var(
                t[j,i],dur[j,i],T[j,i],y[j,i,m],f"itv_mach_{j}_{i}_{m}"
            )

        for w in job_workers[j]:
            z[j,i,w]=model.new_bool_var(f"z_{j}_{i}_{w}")
            worker_intervals[j,i,w]=model.new_optional_interval_var(
                t[j,i],dur[j,i],T[j,i],z[j,i,w],f"itv_worker_{j}_{i}_{w}"
            )

    """Assignment constraints"""
    for (j,i) in operations:
        op=op_types[(j,i)]
        machine_bools=[y[j,i,m] for (m,p) in jobs[j][i]]
        worker_bools=[z[j,i,w] for w in job_workers[j]]

        if op=="M":
            model.add_exactly_one(machine_bools)
            model.add(sum(worker_bools)==0)
        elif op=="W":
            model.add(sum(machine_bools)==0)
            model.add_exactly_one(worker_bools)
        elif op=="BW":
            model.add_exactly_one(machine_bools)
            model.add_exactly_one(worker_bools)


    """Competion constraints"""
    for (j,i) in operations:
        op=op_types[(j,i)]
        if op=="M":
            for m,_ in jobs[j][i]:
                model.add(dur[j,i]==pt_machine[(j,i,m)]).only_enforce_if(y[j,i,m])

        elif op=="W":
            first_m=jobs[j][i][0][0]
            pt_h=pt_human[(j,i,first_m)]
            for w in job_workers[j]:
                model.add(dur[j,i]==pt_h).only_enforce_if(z[j,i,w])

        elif op=="BW":
            for (m,p) in jobs[j][i]:
                acc_dur=max(pt_human[(j,i,m)],pt_machine[(j,i,m)])
                model.add(dur[j,i]==acc_dur).only_enforce_if(y[j,i,m])

    """Precedence constraints"""
    for j in jobs:
        ops=list(jobs[j].keys())
        for k in range(len(ops)-1):
            model.add(T[j,ops[k]]<=t[j,ops[k+1]])

    """No-overlap machines"""
    for m in machines:
        intervals_for_machine=[
            machine_intervals[(j,i,m)]
            for j,i in operations
            if op_types[(j,i)]!="W"
            and any(mach==m for mach,p in jobs[j][i])
        ]
        if intervals_for_machine:
            model.add_no_overlap(intervals_for_machine)

    """Worker no overlap and setup/clean time"""
    for w in workers:
        padded_worker_intervals=[]
        for j,i in operations:
            if w not in job_workers[j]:
                continue
            if (j,i,w) not in z:
                continue

            padded_worker_intervals.append((j,i,w))
        ops_for_worker=padded_worker_intervals
        for idx1 in range(len(ops_for_worker)):
            for idx2 in range(idx1+1,len(ops_for_worker)):
                j1,i1,w1=ops_for_worker[idx1]
                j2,i2,w2=ops_for_worker[idx2]

                extra=(
                (worker_setup_time if j1!=j2 else 0)+
                (cleaning_time if job_groups[j1]!=job_groups[j2] else 0)
                )

                both_assigned=model.new_bool_var(f"both_w{w1}_{j1}{i1}_{j2}{i2}")
                model.add_bool_and(z[j1,i1,w1],z[j2,i2,w2]).OnlyEnforceIf(both_assigned)
                model.add_bool_or([z[j1,i1,w1].Not(),z[j2,i2,w2].Not()]).OnlyEnforceIf(both_assigned.Not())

                order=model.new_bool_var(f"order_w{w1}_{j1}{i1}_{j2}{i2}")
                model.add(t[j2,i2]>=T[j1,i1]+extra).OnlyEnforceIf([both_assigned,order])
                model.add(t[j1,i1]>=T[j2,i2]+extra).OnlyEnforceIf([both_assigned,order.Not()])

    for j in jobs:
        ops=sorted(jobs[j].keys())
        for k in range(len(ops)-1):
            i_curr=ops[k]
            i_next=ops[k+1]
            type_curr=op_types[(j,i_curr)]
            type_next=op_types[(j,i_next)]

            for m1,p1 in jobs[j][i_curr]:
                for m2,p2 in jobs[j][i_next]:
                    setup=machine_setup_time if m1!=m2 else 0
                    if setup==0:
                        continue

                    #collect bools that must be true
                    conds=[]

                    if type_curr in ("M","BW"):
                        conds.append(y[j,i_curr,m1])
                    if type_next in ("M","BW"):
                        conds.append(y[j,i_next,m2])
                    if not conds:
                        continue

                    all_true = model.new_bool_var(f"setup_{j}_{i_curr}_{m1}_{i_next}_{m2}")
                    model.add_bool_and(conds).OnlyEnforceIf(all_true)
                    model.add_bool_or([c.Not() for c in conds]).OnlyEnforceIf(all_true.Not())
                    model.add(t[j, i_next] >= T[j, i_curr] + setup).OnlyEnforceIf(all_true)


    Cmax = model.new_int_var(0, G, "Cmax")
    for j, i in operations:
        model.add(Cmax >= T[j,i])
    model.minimize(Cmax)

    #Solve
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=3600
    solver.parameters.log_search_progress=False
    solver.parameters.num_search_workers=1

    """status = solver.Solve(model)
    solve_time=solver.wall_time


    """
    status = solver.Solve(model)
    solve_time = solver.wall_time

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print(f"\n{'=' * 60}")
        print(f"Makespan: {solver.Value(Cmax)}")
        print(f"{'=' * 60}")

        """for j in jobs:
            print(f"\nJob {j} (group={job_groups[j]})")
            for i in sorted(jobs[j].keys()):
                start = solver.Value(t[j, i])
                finish = solver.Value(T[j, i])
                dur_val = solver.Value(dur[j, i])
                op = op_types[(j, i)]

                assigned_machine = next(
                    (m for m, _ in jobs[j][i] if (j, i, m) in y and solver.Value(y[j, i, m]) == 1),
                    None
                )
                assigned_worker = next(
                    (w for w in job_workers[j] if (j, i, w) in z and solver.Value(z[j, i, w]) == 1),
                    None
                )

                print(f"  Op {i} [{op}]: start={start}, finish={finish}, dur={dur_val}"
                      f" | machine={assigned_machine}, worker={assigned_worker}")"""

    if status == cp_model.OPTIMAL:
        return "OPTIMAL", solver.Value(Cmax), solve_time
    elif status == cp_model.FEASIBLE:
        return "FEASIBLE", solver.Value(Cmax), solve_time
    else:
        return "INFEASIBLE", None, solve_time
#print(DRFJSP_ORTOOLS("BM544_001.txt"))
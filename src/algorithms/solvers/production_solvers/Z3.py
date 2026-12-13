from z3 import *
import matplotlib.pyplot as plt

from src.algorithms.plotters.plotters import machine_schedule_plotter,worker_schedule_plotter
from src.algorithms.plotters.plotting_data import plotting_variables
import time
from src.data_processing.parsers.file_parser import parse_instance_BM, get_due_time
from src.algorithms.solvers.production_solvers.COMPUTE_G import compute_g

def DRFJSP_Z3(instance,instance_dates):
    (num_jobs,
     num_machines,
     num_workers,
     jobs,
     job_workers,
     job_groups,
     op_types,
     pt_human,
     pt_machine,
     setup_time,
     transit_time,
     queue_time,
     total_num_operations,_)=parse_instance_BM(instance)


    due_times=get_due_time(instance_dates)

    #start_dates,due_dates=
    machines=list(range(num_machines))
    workers=list(range(num_workers))
    operations=[(j,i)for j in jobs for i in jobs[j]]

    worker_setup_time = 10
    machine_setup_time = 20
    cleaning_time = 30

    G=compute_g(pt_human,pt_machine)
    t,T,z,y={},{},{},{}

    for j,i in operations:
        t[j,i]=Int(f"t_{j}_{i}")
        T[j,i]=Int(f"T_{j}_{i}")

    constr1=[c for j in jobs for i in jobs[j] for c in(t[j,i]>=0,t[j,i]<=G)]
    constr2=[c for j in jobs for i in jobs[j] for c in(T[j,i]>=0,T[j,i]<=G)]

    for j in jobs:
        for i in jobs[j]:
            for w in job_workers[j]:
                z[j,i,w]=Bool(f"z_{j}_{i}_{w}")
            for(m,_) in jobs[j][i]:
                y[j,i,m]=Bool(f"y_{j}_{i}_{m}")

    assignment_constraints=[]
    for j,i in operations:
        if op_types[(j,i)]=="M":
            assignment_constraints+=[
                PbEq([(y[j,i,m],1)for(m,_) in jobs[j][i]],1),
                PbEq([(z[j,i,w],1)for w in job_workers[j]],0)
            ]
        elif op_types[(j,i)]=="W":
            assignment_constraints+=[
                PbEq([(y[j,i,m],1)for(m,_) in jobs[j][i]],0),
                PbEq([(z[j,i,w],1)for w in job_workers[j]],1)
            ]
        elif op_types[(j,i)]=="BW":
            assignment_constraints+=[
                PbEq([(y[j,i,m],1)for(m,_) in jobs[j][i]],1),
                PbEq([(z[j,i,w],1)for w in job_workers[j]],1)
            ]

    completion_constraints=[]
    for j,i in operations:
        if op_types[(j,i)]=="M":
            for m,_ in jobs[j][i]:
                completion_constraints.append(
                    Implies(y[j,i,m],T[j,i]==t[j,i]+pt_machine[(j,i,m)])
                )
        elif op_types[(j,i)]=="W":
            first_m=jobs[j][i][0][0]
            pt_h=pt_human[(j,i,first_m)]
            for w in job_workers[j]:
                completion_constraints.append(
                    Implies(z[j,i,w],T[j,i]==t[j,i]+pt_human[(j,i,first_m)])
                )
        elif op_types[(j,i)]=="BW":
            for m,_ in jobs[j][i]:
                pt_h=pt_human[(j,i,m)]
                pt_m=pt_machine[(j,i,m)]
                completion_constraints.append(
                    Implies(y[j,i,m],T[j,i]==t[j,i]+If(pt_human[(j,i,m)]>pt_machine[(j,i,m)],
                                                       pt_human[(j,i,m)],pt_machine[(j,i,m)]))
                )

    precedence_constraints=[]
    for j in jobs:
        ops=list(jobs[j].keys())
        for k in range(len(ops)-1):
            precedence_constraints.append(T[j,ops[k]]<=t[j,ops[k+1]])

    no_overlap_machine=[]
    for m in machines:
        for(j1,i1) in operations:
            for(j2,i2) in operations:
                if(j1,i1)>=(j2,i2):
                    continue
                if op_types[(j1,i1)]=="W"or op_types[(j2,i2)]=="W":
                    continue
                if not any(mach==m for mach,_ in jobs[j1][i1]):
                    continue
                if not any(mach==m for mach,_ in jobs[j2][i2]):
                    continue
                no_overlap_machine.append(
                    Implies(And(y[j1,i1,m],y[j2,i2,m]),
                            Or(t[j2,i2]>=T[j1,i1],
                               t[j1,i1]>=T[j2,i2]))
                )

    no_overlap_worker=[]
    for(j1,i1) in operations:
        for(j2,i2) in operations:
            if(j1,i1)>=(j2,i2):continue
            for w in set(job_workers[j1])&set(job_workers[j2]): #intersection
                if(j1,i1,w)not in z or(j2,i2,w)not in z:
                    continue
                extra=(worker_setup_time if j1!=j2 else 0)+(cleaning_time if job_groups[j1]!=job_groups[j2] else 0)
                no_overlap_worker.append(
                    Implies(And(z[j1,i1,w],z[j2,i2,w]),
                            Or(t[j2,i2]>=T[j1,i1]+extra,
                               t[j1,i1]>=T[j2,i2]+extra))
                )

    setup_constraints=[]
    for j in jobs:
        ops=sorted(jobs[j].keys())
        for k in range(len(ops)-1):
            i_curr,i_next=ops[k],ops[k+1]
            type_curr=op_types[(j,i_curr)]
            type_next=op_types[(j,i_next)]
            #skip if neither op uses a machine
            if type_curr not in ("M","BW") and type_next not in ("M","BW"):
                continue
            for(m1,_) in jobs[j][i_curr]:
                for(m2,_) in jobs[j][i_next]:
                    setup=machine_setup_time if m1!=m2 else 0
                    for w1 in job_workers[j]:
                        for w2 in job_workers[j]:
                            conds=[]

                            if type_curr in("M","BW"):
                                conds.append(y[j,i_curr,m1]) #which machine is used for i_curr
                            if type_curr in("W","BW"):
                                conds.append(z[j,i_curr,w1]) #which worker is used for i_curr
                            if type_next in("M","BW"):
                                conds.append(y[j,i_next,m2]) #which machine is used for i_next
                            if type_next in("W","BW"):
                                conds.append(z[j,i_next,w2]) #which worker is used for i_next
                            setup_constraints.append(
                                Implies(And(conds),
                                        t[j,i_next]>=T[j,i_curr]+setup)
                            )

    opt = Optimize()
    """Tardiness"""
    tardiness={}
    for j in jobs:
        last_op=list(jobs[j].keys())[-1]
        d_j=due_times[j]
        tardiness[j] = Int(f"tardiness_{j}")
        opt.add(tardiness[j]==If(T[j,last_op]>d_j,T[j,last_op]-d_j,0))

    total_tardiness = Int("total_tardiness")
    opt.add(total_tardiness == Sum([tardiness[j] for j in jobs]))


    # Number of tardy jobs
    tardy = {}
    for j in jobs:
        last_op = list(jobs[j].keys())[-1]
        tardy[j] = Bool(f"tardy_{j}")
        opt.add(tardy[j] == (T[j, last_op] > due_times[j]))

    num_tardy = Int("num_tardy")
    opt.add(num_tardy == Sum([If(tardy[j], 1, 0) for j in jobs]))
    "lateness"
    lateness={}
    for j in jobs:
        last_op = list(jobs[j].keys())[-1]
        d_j = due_times[j]
        lateness[j] = Int(f"Lateness_{j}")
        opt.add(lateness[j]==T[j,last_op]-d_j)


    total_latenss=Int("total_latenss")
    opt.add(total_latenss==sum([lateness[j] for j in jobs]))

    Cmax=Int('Cmax')
    opt.add(Cmax>=0,Cmax<=G)
    makespan=[Cmax>=T[j,i] for(j,i) in operations]
    opt.add(makespan)

    opt.add(constr1)
    opt.add(constr2)
    opt.add(assignment_constraints)
    opt.add(completion_constraints)
    opt.add(precedence_constraints)
    opt.add(no_overlap_machine)
    opt.add(no_overlap_worker)
    opt.add(setup_constraints)

    #opt.minimize(Cmax)
    opt.minimize(total_latenss)
    opt.set('timeout',3600000)
    set_param('verbose',0)

    result=opt.check()


    if result==sat:
        model=opt.model()
        makespan=model[Cmax]
        lateness=model[total_latenss]
        tardiness=model[total_tardiness]
        stats = opt.statistics()
        solver_time=(stats.get_key_value('time'))

        """for(j,i) in operations:
            print(f"Job {j}, Op {i}: start={model[t[j,i]]}, finish={model[T[j,i]]}")
            for(m,_) in jobs[j][i]:
                if is_true(model[y[j,i,m]]):
                    print(f"  -> Machine {m}")
            for w in job_workers[j]:
                if(j,i,w) in z and is_true(model[z[j,i,w]]):
                    print(f"  -> Worker {w}")"""
        return result, makespan,lateness,total_tardiness, solver_time
    else:
        return result, None,None

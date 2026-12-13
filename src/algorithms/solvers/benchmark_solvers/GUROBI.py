import gurobipy as gp
from gurobipy import GRB
from src.data_processing.parsers.file_parser import parse_instance_BM
from src.algorithms.solvers.benchmark_solvers.COMPUTE_G import compute_g
from config import DATA_DIR
    #load instance
def DRFJSP_GUROBI(instance):

    (num_jobs,num_machines,num_workers,jobs,job_workers,
     job_groups,op_types,pt_human,pt_machine,setup_time,transit_time,queue_time,
     total_num_operations,_)=parse_instance_BM(instance)

    machines=list(range(num_machines))
    workers=list(range(num_workers))

    operations=[(j,i) for j in jobs for i in jobs[j]]

    G=compute_g(pt_human,pt_machine)
    M=G #Big-M,

    model=gp.Model()

    worker_setup_time = 10
    machine_setup_time = 20
    cleaning_time = 30

    t={(j,i):model.addVar(lb=0,ub=G,vtype=GRB.INTEGER,name=f"t_{j}_{i}") for (j,i) in operations}
    T={(j,i):model.addVar(lb=0,ub=G,vtype=GRB.INTEGER,name=f"T_{j}_{i}") for (j,i) in operations}

    y={(j,i,m): model.addVar(vtype=GRB.BINARY,name=f"y_{j}{i}{m}")
       for j in jobs for i in jobs[j] for(m,_) in jobs[j][i]}

    z={(j,i,w): model.addVar(vtype=GRB.BINARY,name=f"z_{j}{i}{w}")
       for j in jobs for i in jobs[j] for w in job_workers[j]}

    #Ordering variables
    delta_m={}
    delta_w={}

    for m in machines:
        for (j1,i1) in operations:
            for (j2,i2) in operations:
                if (j1,i1)<(j2,i2):
                    delta_m[j1,i1,j2,i2,m]=model.addVar(vtype=GRB.BINARY,name=f"dM_{j1,i1,j2,i2,m}")

    for (j1,i1) in operations:
        for (j2,i2) in operations:
            if (j1,i1)<(j2,i2):
                for w in set(job_workers[j1]) & set(job_workers[j2]):
                    delta_w[j1,i1,j2,i2,w]=model.addVar(vtype=GRB.BINARY,name=f"dW_{j1,i1,j2,i2,w}")

    Cmax=model.addVar(vtype=GRB.INTEGER,lb=0,ub=G,name="Cmax")

    #Assignment constraints
    for j,i in operations:
        if op_types[(j,i)]=="M":
            model.addConstr(gp.quicksum(y[j,i,m] for (m,p) in jobs[j][i])==1)
            model.addConstr(gp.quicksum(z[j,i,w] for w in job_workers[j])==0)
        elif op_types[(j,i)]=="W":
            model.addConstr(gp.quicksum(y[j,i,m] for (m,p) in jobs[j][i])==0)
            model.addConstr(gp.quicksum(z[j,i,w] for w in job_workers[j])==1)
        elif op_types[(j,i)]=="BW":
            model.addConstr(gp.quicksum(z[j,i,w] for w in job_workers[j])==1)
            model.addConstr(gp.quicksum(y[j,i,m] for (m,p) in jobs[j][i])==1)

    #Completion constraints
    for (j,i) in operations:
        if op_types[(j,i)]=="W":
            m0=jobs[j][i][0][0]
            model.addConstr(
                 T[j, i] == t[j, i] + gp.quicksum(
                     pt_human[(j, i, m0)] * z[j, i, w]
                      for w in job_workers[j]
                 )
             )
        elif op_types[(j,i)]=="M":
            model.addConstr(
                T[j,i]==t[j,i]+gp.quicksum(pt_machine[(j,i,m)]*y[j,i,m]
                                           for m,_ in jobs[j][i])
            )
        elif op_types[(j,i)]=="BW":
            model.addConstr(
                T[j, i] == t[j, i] + gp.quicksum(max(pt_human[(j,i,m)],pt_machine[(j,i,m)]) * y[j,i,m]
                                                 for m, _ in jobs[j][i])
            )
    #Precedence
    for j in jobs:
        ops=list(jobs[j].keys())
        for k in range(len(ops)-1):
            model.addConstr(T[j,ops[k]]<=t[j,ops[k+1]])


    #machine no-overlap
    for m in machines:
        for (j1,i1) in operations:
            for (j2,i2) in operations:
                if (j1,i1)>=(j2,i2):
                    continue
                if op_types[(j1,i1)]=="W" or op_types[(j2,i2)]=="W":
                    continue
                if not any(mach==m for mach,_ in jobs[j1][i1]):
                    continue
                if not any(mach==m for mach,_ in jobs[j2][i2]):
                    continue
                d=delta_m[j1,i1,j2,i2,m]
                model.addConstr(t[j2,i2]>=T[j1,i1]-M*(3-y[j1,i1,m]-y[j2,i2,m]-d))
                model.addConstr(t[j1,i1]>=T[j2,i2]-M*(2-y[j1,i1,m]-y[j2,i2,m]+d))




    for (j1,i1) in operations:
        for (j2,i2) in operations:
            if (j1,i1)>=(j2,i2):
                continue
            for w in set(job_workers[j1]) & set(job_workers[j2]):
                if (j1,i1,w) not in z or (j2,i2,w) not in z:
                    continue
                extra=(worker_setup_time if j1!=j2 else 0)+(cleaning_time if job_groups[j1]!=job_groups[j2] else 0)
                d=delta_w[j1,i1,j2,i2,w]
                model.addConstr(
                    t[j2,i2]>=T[j1,i1]+extra-M*(3-z[j1,i1,w]-z[j2,i2,w]-d)
                )
                model.addConstr(
                    t[j1,i1]>=T[j2,i2]+extra-M*(2-z[j1,i1,w]-z[j2,i2,w]+d)
                )

            # Setup constraints

    for j in jobs:
        ops=sorted(jobs[j].keys())
        for k in range(len(ops)-1):
            i_curr,i_next = ops[k],ops[k+1]
            type_curr, type_next=op_types[(j,i_curr)], op_types[(j,i_next)]
            if type_curr not in ("M","BW") and type_next not in ("M","BW"):
                continue
            for (m1,_) in jobs[j][i_curr]:
                for (m2,_) in jobs[j][i_next]:
                    setup=machine_setup_time if m1!=m2 else 0

                    for w1 in job_workers[j]:
                        for w2 in job_workers[j]:
                            conds=[]

                            if type_curr in ("M","BW"):
                                conds.append(y[j,i_curr,m1])
                            if type_curr in ("W","BW"):
                                conds.append(z[j,i_curr,w1])
                            if type_next in ("M","BW"):
                                conds.append(y[j,i_next,m2])
                            if type_next in ("W","BW"):
                                conds.append(z[j,i_next,w2])

                            model.addConstr(
                                t[j, i_next]>=T[j, i_curr]+setup-M*(len(conds)-gp.quicksum(conds))
                    )

    #Makespan
    for j,i in operations:
        model.addConstr(Cmax>=T[j,i])

    model.setObjective(Cmax,GRB.MINIMIZE)

    model.setParam("TimeLimit", 3600)
    #model.setParam("Threads",1)
    model.setParam("OutputFlag", 0)  # suppress Gurobi console output
    model.optimize()

    solve_time=model.Runtime
    if model.Status==GRB.OPTIMAL:
        return "OPTIMAL",int(Cmax.X),solve_time
    elif model.Status==GRB.TIME_LIMIT and model.SolCount>0:
        return "FEASIBLE",int(Cmax.X),solve_time
    else:
        return "INFEASIBLE",None,None

#print(DRFJSP_GUROBI(f"{DATA_DIR}/benchmark_instances/BM544_001.txt"))
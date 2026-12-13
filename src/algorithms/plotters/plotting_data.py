"""
Helper functions for plotting
"""
from z3 import *

#%% ── Z3 helpers ──────────────────────────────────────────────────────────────

def z3_val_int(model, expr):
    return model.evaluate(expr, model_completion=True).as_long()

def z3_val_bool(model, expr):
    return is_true(model.evaluate(expr, model_completion=True))

def get_z3_model(slv):
    """
    Returns (status, model or None).
    Works for z3.Solver and z3.Optimize.
    """
    res = slv.check()

    if res == sat:
        try:
            m = slv.model_of_last_sat_result()  # Optimize (robust)
        except Exception:
            m = slv.model()                     # Solver or Optimize
        return res, m

    if res == unknown:
        # If Optimize timed out it may still provide a model; Solver typically won't.
        try:
            m = slv.model_of_last_sat_result()
            return res, m
        except Exception:
            try:
                m = slv.model()
                return res, m
            except Exception:
                return res, None

    return res, None  # unsat


def z3_bool(m, expr):
    v = m.evaluate(expr, model_completion=True)
    return is_true(v)


def z3_int(m, expr):
    v = m.evaluate(expr, model_completion=True)
    return v.as_long()


def z3_num_as_float(m, expr):
    """For Real, return a float (approx). If it's Int, still fine."""
    v = m.evaluate(expr, model_completion=True)
    if v.sort().kind() == Z3_INT_SORT:
        return float(v.as_long())
    if v.sort().kind() == Z3_REAL_SORT:
        return float(v.numerator_as_long()) / float(v.denominator_as_long())
    return float(str(v))  # fallback


def extract_schedule_rows_z3(m, x, t, T, *, include_unassigned=False):
    """
    x: dict[(j,i,m,w)] -> BoolRef
    t: dict[(j,i)]     -> ArithRef (Int/Real)
    T: dict[(j,i)]     -> ArithRef (Int/Real)

    Returns: list[dict] rows suitable for Gantt plotting.
    """
    rows = []
    for (j, i, mm, w), xvar in x.items():
        if z3_bool(m, xvar):
            s = m.evaluate(t[(j, i)], model_completion=True)
            f = m.evaluate(T[(j, i)], model_completion=True)

            if s.sort().kind() == Z3_INT_SORT and f.sort().kind() == Z3_INT_SORT:
                s_val, f_val = s.as_long(), f.as_long()
            else:
                s_val = z3_num_as_float(m, t[(j, i)])
                f_val = z3_num_as_float(m, T[(j, i)])

            rows.append({
                "job": j, "op": i, "machine": mm, "worker": w,
                "start": s_val, "finish": f_val,
                "duration": f_val - s_val,
            })

        elif include_unassigned:
            rows.append({
                "job": j, "op": i, "machine": mm, "worker": w,
                "start": None, "finish": None, "duration": None,
            })

    return rows


def solve_and_extract(slv, x, t, T):
    status, m = get_z3_model(slv)
    if m is None:
        return status, None, []
    rows = extract_schedule_rows_z3(m, x, t, T)
    return status, m, rows


def extract_z3_rows(model, x, t, T):
    rows = []
    for (j, i, m, w), var in x.items():
        if z3_val_bool(model, var):
            s = z3_val_int(model, t[(j, i)])
            f = z3_val_int(model, T[(j, i)])
            rows.append({
                "job": j, "operation": i, "machine": m, "worker": w,
                "start": s, "finish": f, "duration": f - s,
                "label_worker":  f"J{j}\nO{i}\n(W{w})",
                "label_machine": f"J{j}\nO{i}\n(M{m})",
            })
    return rows


#%% ── OR-Tools helpers ────────────────────────────────────────────────────────

def extract_ortools_rows(solver, x, t, T):
    rows = []
    for (j, i, m, w), var in x.items():
        if solver.Value(var) == 1:
            s = solver.Value(t[(j, i)])
            f = solver.Value(T[(j, i)])
            rows.append({
                "job": j, "operation": i, "machine": m, "worker": w,
                "start": s, "finish": f, "duration": f - s,
                "label_worker":  f"J{j}\nO{i}\n(W{w})",
                "label_machine": f"J{j}\nO{i}\n(M{m})",
            })
    return rows


def extract_gurobi_rows(x, t, T):

    rows = []
    for (j, i, m, w), var in x.items():
        if var.X > 0.5:
            s = t[(j, i)].X
            f = T[(j, i)].X
            rows.append({
                "job": j, "operation": i, "machine": m, "worker": w,
                "start": s, "finish": f, "duration": f - s,
                "label_worker":  f"J{j}\nO{i}\n(W{w})",
                "label_machine": f"J{j}\nO{i}\n(M{m})",
            })
    return rows

extract_rows_gurobi = extract_gurobi_rows




def plotting_variables(rows):
    """
    Compute sorted machine/worker lists and their y-axis positions for Gantt plots.

    Returns
    -------
    machines      : sorted list of machine ids
    ypos_machines : dict  machine -> y position
    workers       : sorted list of worker ids
    ypos_workers  : dict  worker  -> y position
    """
    machines = sorted({r["machine"] for r in rows})
    ypos_machines = {m: 4 * idx for idx, m in enumerate(machines)}
    workers = sorted({r["worker"] for r in rows})
    ypos_workers = {w: 4 * idx for idx, w in enumerate(workers)}
    return machines, ypos_machines, workers, ypos_workers
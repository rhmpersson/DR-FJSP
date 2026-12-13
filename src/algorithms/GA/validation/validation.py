# -*- coding: utf-8 -*-
"""
Validation tests to check if GA assignments fullfills the constraints of the model.
 
"""

def check_worker_overlaps(schedule):
    rows = sorted(schedule, key=lambda r: (r["worker"], r["start_time"]))
    found = False

    for i in range(1, len(rows)):
        prev = rows[i - 1]
        cur = rows[i]

        if prev["worker"] != cur["worker"]:
            continue

        prev_end = prev["finish_time_worker"]
        cur_start = cur["start_time"]
        slack = cur_start - prev_end

        print(
            f'W{cur["worker"]}: '
            f'prev J{prev["job"]}-O{prev["operation"]} '
            f'[{prev["start_time"]}, {prev_end}]  ->  '
            f'cur J{cur["job"]}-O{cur["operation"]} '
            f'[{cur_start}, {cur["finish_time_worker"]}]  '
            f'slack={slack}'
        )

        if cur_start < prev_end:
            found = True
            print("  OVERLAP DETECTED")
            raise ValueError

    if not found:
        print("No worker overlaps detected.")

def check_machine_overlaps(schedule):
    rows = sorted(schedule, key=lambda r: (r["machine"], r["start_time"]))
    for i in range(1, len(rows)):
        prev = rows[i-1]
        cur = rows[i]
        if prev["machine"] == cur["machine"]:
            if cur["start_time"] < prev["finish_time_machine"]:
                print(
                    "MACHINE OVERLAP:",
                    f'M{cur["machine"]}',
                    f'prev J{prev["job"]}-O{prev["operation"]} '
                    f'[{prev["start_time"]}, {prev["finish_time_machine"]}]',
                    f'cur J{cur["job"]}-O{cur["operation"]} '
                    f'[{cur["start_time"]}, {cur["finish_time_machine"]}]'
                )
                raise ValueError
def validate_plotted_worker_segments(rows):
    rows = sorted(rows, key=lambda r: (r["worker"], r["start_time"]))
    found = False

    for i in range(1, len(rows)):
        prev = rows[i - 1]
        cur = rows[i]

        if prev["worker"] != cur["worker"]:
            continue

        prev_setup_end = prev["start_time"] + prev.get("setup_time", 0)
        prev_proc_end = prev["finish_time_worker"]

        cur_setup_start = cur["start_time"]
        cur_setup_end = cur_setup_start + cur.get("setup_time", 0)
        cur_proc_start = cur_setup_end
        cur_proc_end = cur["finish_time_worker"]

        if cur_setup_start < prev_proc_end:
            found = True
            print(
                "WORKER PLOT OVERLAP",
                f'W{cur["worker"]}',
                f'prev J{prev["job"]}-O{prev["operation"]} proc=[{prev_setup_end},{prev_proc_end}]',
                f'cur  J{cur["job"]}-O{cur["operation"]} setup=[{cur_setup_start},{cur_setup_end}] proc=[{cur_proc_start},{cur_proc_end}]'
            )

    if not found:
        print("No worker-plot overlaps.")
def validate_plotted_machine_segments(rows):
    rows = sorted(rows, key=lambda r: (r["machine"], r["start_time"]))
    found = False

    for i in range(1, len(rows)):
        prev = rows[i - 1]
        cur = rows[i]

        if prev["machine"] != cur["machine"]:
            continue

        prev_setup_end = prev["start_time"] + prev.get("setup_time", 0)

        prev_proc_end = prev["finish_time_machine"] - prev.get("queue_time", 0)
        prev_queue_end = prev["finish_time_machine"]
        
        cur_setup_start = cur["start_time"]
        cur_setup_end = cur_setup_start + cur.get("setup_time", 0)
        cur_proc_start = cur_setup_end
        cur_proc_end = cur["finish_time_machine"] - cur.get("queue_time", 0)
        cur_queue_end = cur["finish_time_machine"]

        if cur_setup_start < prev_queue_end:
            found = True
            print(
                "MACHINE PLOT OVERLAP",
                f'M{cur["machine"]}',
                f'prev J{prev["job"]}-O{prev["operation"]} setup/proc/queue=[{prev["start_time"]},{prev_setup_end},{prev_proc_end},{prev_queue_end}]',
                f'cur  J{cur["job"]}-O{cur["operation"]} setup/proc/queue=[{cur["start_time"]},{cur_setup_end},{cur_proc_end},{cur_queue_end}]'
            )

    if not found:
        print("No machine-plot overlaps.")
def validate_against_ortools_semantics(schedule):
    violations = []

    # Add pool if not present
    for r in schedule:
        if "pool" not in r:
            r["pool"] = r.get("job_pool", None)

    # 1. Precedence
    for j in sorted(set(r["job"] for r in schedule)):
        ops = sorted([r for r in schedule if r["job"] == j], key=lambda r: r["operation"])
        for a, b in zip(ops, ops[1:]):
            if b["start_time"] < a["finish_time_job"]:
                violations.append(("precedence", a, b))

    # 2. Machine setup between consecutive job operations
    for j in sorted(set(r["job"] for r in schedule)):
        ops = sorted([r for r in schedule if r["job"] == j], key=lambda r: r["operation"])
        for a, b in zip(ops, ops[1:]):
            setup = 5 if a["machine"] != b["machine"] else 0
            if b["start_time"] < a["finish_time_job"] + setup:
                violations.append(("machine_setup", a, b))

    # 3. Machine no-overlap, active machine only
    machine_ops = [r for r in schedule if r["processing_time_machine"] > 0]
    for idx, a in enumerate(machine_ops):
        for b in machine_ops[idx+1:]:
            if a["machine"] != b["machine"]:
                continue
            ok = (
                b["start_time"] >= a["finish_time_job"] or
                a["start_time"] >= b["finish_time_job"]
            )
            if not ok:
                violations.append(("machine_overlap", a, b))

    # 4. Worker no-overlap with setup/cleaning
    worker_ops = [r for r in schedule if r["processing_time_human"] > 0]
    for idx, a in enumerate(worker_ops):
        for b in worker_ops[idx+1:]:
            if a["worker"] != b["worker"]:
                continue

            extra_ab = 0
            if a["job"] != b["job"]:
                extra_ab += 10
            if a.get("pool") != b.get("pool"):
                extra_ab += 10

            extra_ba = extra_ab

            ok = (
                b["start_time"] >= a["finish_time_job"] + extra_ab or
                a["start_time"] >= b["finish_time_job"] + extra_ba
            )
            if not ok:
                violations.append(("worker_overlap_setup", a, b))
    for r in schedule:
        pt_h = r["processing_time_human"]
        pt_m = r["processing_time_machine"]
    
        if pt_h > 0 and pt_m > 0:
            expected = r["start_time"] + max(pt_h, pt_m)
        elif pt_m > 0:
            expected = r["start_time"] + pt_m
        elif pt_h > 0:
            expected = r["start_time"] + pt_h
        else:
            violations.append(("inactive_operation", r))
            continue
    
        if r["finish_time_job"] != expected:
            violations.append(("duration_mismatch", r, expected))

    return violations

def print_violations(violations):
    for v in violations[:10]:
        kind = v[0]
    
        if kind == "duration_mismatch":
            _, r, expected = v
            print(kind)
            print(
                "R:", r["job"], r["operation"],
                r["start_time"], r["finish_time_job"],
                "expected", expected,
                "m", r["machine"], "w", r["worker"],
                "pt_h", r["processing_time_human"],
                "pt_m", r["processing_time_machine"],
            )
    
        elif kind == "inactive_operation":
            _, r = v
            print(kind)
            print("R:", r)
    
        else:
            _, a, b = v
            print(kind)
            print("A:", a["job"], a["operation"], a["start_time"], a["finish_time_job"], "m", a["machine"], "w", a["worker"])
            print("B:", b["job"], b["operation"], b["start_time"], b["finish_time_job"], "m", b["machine"], "w", b["worker"])
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import cm
from matplotlib.patches import Patch

def plotting_settings(rows,n_rows=None,  mode="full", named=False):
    makespan = max(r["finish_time_job"] for r in rows)
    width_scale = 2.5
    if mode == "full":
        fig_width = 20
        fig_width *= (width_scale  if named else 1.5)
        fig_height = 10
        fs = 11
        h = 0.9
        row_spacing = 1.1
    elif mode == "paper":
        fig_width = max(14, makespan * 0.08)
        fig_width *= (width_scale if named else 1.5)

        fig_height = max(8, (n_rows or len(rows)) * 0.7)
        fs = 11
        h = 1.2
        row_spacing = 2.0

    fig, ax = plt.subplots(figsize=(fig_width, fig_height))

    return fig, ax, fs, h, row_spacing, makespan
#Plot Schedule for each machine
def machine_schedule_plotter(rows,machines, ypos,named=False):
    if named == True:
        label ="_name"
    else:
        label =""
    fig, ax, fs, h,_ = plotting_settings(rows)
    rows.sort(key=lambda r: (r["machine"], r["start_time"]))
    cmap = plt.get_cmap("tab20")
    colors = [cmap(i) for i in range(20)]
    for i,r in enumerate(rows):
        c = colors[r["job"]%20]
        y = ypos[r["machine"]]
        ax.barh(y=y, width=r["finish_time_job"]-r["start_time"], left=r["start_time"], height=h,
                color=c, edgecolor='k')
        ax.text(r["start_time"] + (r["finish_time_job"]-r["start_time"])/2, y, r[f"label_worker{label}"],
                va="center", ha="center", fontsize=fs, fontweight="bold")

    ax.set_yticks(list(ypos.values()), [f"M{m}" for m in machines])
    ax.set_xlabel("Time")
    ax.tick_params(axis='both', which='major', labelsize=fs)
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    return fig, ax

def worker_schedule_plotter(rows, workers, ypos,named=False):
    if named == True:
        label ="_name"
    else:
        label =""
    cmap = plt.get_cmap("tab20")
    colors = [cmap(i) for i in range(20)]
    
    fig, ax, fs, h, _ = plotting_settings(rows)
    #Sort after worker and start time
    rows.sort(key=lambda r: (r["worker"], r["start_time"]))
    for i, r in enumerate(rows):
        # y-coordinate indicates worker
        c = colors[r["job"]%20]
        y = ypos[r["worker"]]
        ax.barh(y=y, width=r["finish_time_job"]-r["start_time"], left=r["start_time"], height=h,
                color=c, edgecolor='k')
        ax.text(r["start_time"] + (r["finish_time_job"]-r["start_time"])/2, y, r[f"label_machine{label}"],
                va="center", ha="center", fontsize=fs, fontweight="bold")

    ax.set_yticks(list(ypos.values()), [f"W{w}" for w in workers],fontsize=fs)
    ax.tick_params(axis='both', which='major', labelsize=fs)
    ax.set_xlabel("Time",fontsize=fs)
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    return fig, ax





def make_job_colors(schedule, cmap_name="Set3"):
    jobs = sorted({task["job"] for task in schedule})
    cmap = cm.get_cmap(cmap_name, len(jobs))
    # sample more colors than needed
    raw_colors = [cmap(i) for i in np.linspace(0, 1, len(jobs) * 2)]
    
    # filter out gray-ish colors
    colors = [c for c in raw_colors if not is_gray(c)]
    
    # fallback if too many jobs
    if len(colors) < len(jobs):
        colors = raw_colors[:len(jobs)]

    return {job: colors[i] for i, job in enumerate(jobs)}


def is_gray(color, tol=0.05):
    r, g, b, *_ = color
    return abs(r - g) < tol and abs(g - b) < tol

    
def worker_schedule_plotter2(rows, workers, ypos, named=False):
    PLOT_LIMIT = 1600

    rows = [
        r for r in rows
        if r["start_time"] <= PLOT_LIMIT
    ]
    
    if named:
        label = "_name"
        workers = workers[1]
    else:
        label = ""
        workers = workers[0]
        workers = {w:'W'+ str(w) for w in workers}



    job_colors = make_job_colors(rows)
    worker_keys = sorted(ypos.keys())
    n_rows = len(worker_keys)
    
    fig, ax, fs, h,row_spacing, makespan = plotting_settings(rows, n_rows=n_rows,named=named)
    ypos = {k: i * row_spacing for i, k in enumerate(worker_keys)}

    thin_h = h * 0.25
    proc_h = h* 1.2
    line_spacing = 0.9
    
    rows = sorted(rows, key=lambda r: (r["worker"], r["start_time"]))
    ys = sorted(ypos.values())
    print("worker y positions:", ys[:10])
    print("min spacing:", min(b - a for a, b in zip(ys, ys[1:])))
    print("h =", h)
    for r in rows:
        c = job_colors[r["job"]]
        y = ypos[r["worker"]]

        start = r["worker_proc_start"]
        setup = r.get("setup_time")
        queue = r.get("queue_time")
        transit = r.get("transit_time")
        proc = r.get("processing_time_human")
        proc = r["worker_proc_end"] - r["worker_proc_start"]


        setup_start = r.get("setup_start")
        setup_end = r.get("setup_end")
        #If there is a setup time we plot a bar until processing time starts.
        if setup > 0:
            ax.broken_barh(
                [(setup_start, setup_end-setup_start)],
                (y - thin_h/2, thin_h),
                facecolors="darkgray",
                edgecolors="black",
                linewidth=1.0,
                zorder=4)


        worker_start = r.get("worker_proc_start")
        worker_end = r.get("worker_proc_end")
        machine_end = r.get("machine_proc_end")
        # Check that processing time is non zero.
        # If machine time and worker time is the same, plot one bar
        # If machine time or worker time is greater than the other 
        # Show that the process continues by itself with tranperency 
        human_active = r["processing_time_human"] > 0
        machine_active = r["processing_time_machine"] > 0
        
        if human_active:
            if machine_active:
                # BW operation
                ax.broken_barh(
                    [(worker_start, worker_end - worker_start)],
                    (y - proc_h / 2, proc_h),
                    facecolors=c,
                    edgecolors="black",
                    linewidth=0.8,
                    zorder=3,
                )
            else:
                # Worker-only operation
                ax.broken_barh(
                    [(worker_start, worker_end - worker_start)],
                    (y - proc_h / 2, proc_h),
                    facecolors=c,
                    edgecolors="black",
                    hatch="--",
                    linewidth=0.8,
                    alpha=0.75,
                    zorder=3,
                )
                
        
        # if proc > 0:
        #     if machine_end == worker_end:
        #         ax.broken_barh(
        #             [(worker_start, worker_end-worker_start)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             linewidth=0.6
        #         )
        
        #     elif machine_end > worker_end:
        #         ax.broken_barh(
        #             [(worker_start, worker_end-worker_start)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             linewidth=0.6
        #         )
        #         ax.broken_barh(
        #             [(worker_end, machine_end-worker_end)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             hatch="////",
        #             linewidth=0.6
        #         )
        #     else:
        #         ax.broken_barh(
        #             [(worker_start, machine_end-worker_start)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             linewidth=0.6
        #         )
        #         ax.broken_barh(
        #             [(machine_end, worker_end-machine_end)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             hatch="--",
        #             linewidth=0.6,
        #             alpha=0.5
        #             )
                
        queue_start = r.get("queue_start")
        queue_end = r.get("queue_end")
        #If there is a queue time plot thinner bar
        #From end of machine time to queue end
        if queue > 0:
            ax.broken_barh(
                [(queue_start, queue_end-queue_start)],
                (y - thin_h / 2, thin_h),
                facecolors="lightgray",
                edgecolors="black",
                hatch="////",
                linewidth=0.5
            )
            
        transit_start = r.get("transit_start")
        transit_end = r.get("transit_end")
        if transit > 0:
            ax.broken_barh(
                [(transit_start, transit_end-transit_start)],
                (y - thin_h / 2, thin_h),
                facecolors="gray",
                edgecolors="black",
                hatch="xxx",
                linewidth=0.5
            )

        if human_active:
            ax.text(
                start + setup + max(proc,0) / 2,
                y,
                r.get(f"label_machine{label}", f'J{r["job"]}-O{r["operation"]}'),
                va="center",
                ha="center",
                fontsize=fs,
                fontweight="bold",
                linespacing=line_spacing,
                bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=0.3)
            )

    ax.set_xlim(-30, min(makespan+190,PLOT_LIMIT))
    ax.set_xticks(np.arange(0, min(makespan + 10,PLOT_LIMIT), 30))
    ax.tick_params(axis='x', labelsize=fs * 2)
    ytick_labels = sorted(ypos.keys())
    ytick_positions = [ypos[k] for k in ytick_labels]
   # ytick_positions = [ypos[k] for k in sorted(ypos.keys())]
    #ytick_labels = [workers[k] for k in sorted(ypos.keys())]
    ax.set_yticks(ytick_positions, ytick_labels, fontsize=fs*2)
    ax.tick_params(axis='both', which='major', labelsize=fs*2)
    ax.set_xlabel("Time", fontsize=fs*3)
    ax.set_ylabel("Worker", fontsize=fs*3)

    ax.grid(True, axis="x", linestyle="--", alpha=0.4)

    legend_handles = [
    Patch(facecolor="darkgray", edgecolor="black", label="Setup / changeover"),
    Patch(facecolor="tab:blue", edgecolor="black", label="Processing (same job keeps same color)"),
    Patch(facecolor="tab:blue", edgecolor="black", hatch="////",alpha=0.5, label="Processing (only machine)"),
    Patch(facecolor="tab:blue", edgecolor="black", hatch="--",alpha=0.5, label="Processing (only worker)"),
    Patch(facecolor="lightgray", edgecolor="black", hatch="////", label="Queue / waiting time"),
    Patch(facecolor="gray", edgecolor="black", hatch="xxx", label="Cleaning / transit time")
    ]
    
    ax.legend(
        handles=legend_handles,
        loc="upper right",
        fontsize=fs*3,
        frameon=True
        )  
    return fig, ax

def machine_schedule_plotter2(rows, machines, ypos, named=False):
    PLOT_LIMIT = 1600
    rows = [
        r for r in rows
        if r["start_time"] <= PLOT_LIMIT
    ]
    
    if named:
        label = "_name"
        machines = machines[1]
    else:
        label = ""
        machines = machines[0]
        machines = {m:'M'+str(m) for m in machines}



    job_colors = make_job_colors(rows)
    machine_keys = sorted(ypos.keys())
    n_rows = len(machine_keys)
    fig, ax, fs, h, row_spacing,makespan = plotting_settings(rows, n_rows=n_rows,named=named)
    ypos = {k: i * row_spacing for i, k in enumerate(machine_keys)}
    
    thin_h = h * 0.25
    proc_h = h* 1.2
    line_spacing = 0.9
    rows = sorted(rows, key=lambda r: (r["machine"], r["start_time"]))
  
    for r in rows:
        c = job_colors[r["job"]]
        y = ypos[r["machine"]]
        
        start = r["machine_proc_start"]
        setup = r.get("setup_time")
        queue = r.get("queue_time")
        transit = r.get("transit_time")
        proc = r["machine_proc_end"] - r["machine_proc_start"]
        
        setup_start = r.get("setup_start")
        setup_end = r.get("setup_end")
        if setup > 0:
            ax.broken_barh(
                [(setup_start, setup_end-setup_start)],
                (y - thin_h / 2, thin_h),
                facecolors="darkgray",
                edgecolors="black",
                linewidth=0.4
            )

        machine_start = r.get("machine_proc_start")
        machine_end = r.get("machine_proc_end")
        worker_start = r.get("worker_proc_start")
        worker_end = r.get("worker_proc_end")
        human_active = r["processing_time_human"] > 0
        machine_active = r["processing_time_machine"] > 0
        
        if machine_active:
            if human_active:
                # BW operation
                ax.broken_barh(
                    [(machine_start, machine_end - machine_start)],
                    (y - proc_h / 2, proc_h),
                    facecolors=c,
                    edgecolors="black",
                    linewidth=0.8,
                    zorder=3,
                )
            else:
                # Machine-only operation
                ax.broken_barh(
                    [(machine_start, machine_end - machine_start)],
                    (y - proc_h / 2, proc_h),
                    facecolors=c,
                    edgecolors="black",
                    hatch="////",
                    linewidth=0.8,
                    alpha=0.75,
                    zorder=3,
                )
        # if proc > 0 :
        #     if machine_end == worker_end:
        #         ax.broken_barh(
        #             [(machine_start, machine_end-machine_start)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             linewidth=0.6
        #         )
        #     elif machine_end > worker_end:
        #         ax.broken_barh(
        #             [(machine_start, worker_end-machine_start)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             linewidth=0.6
        #         )
        #         ax.broken_barh(
        #             [(worker_end, machine_end-worker_end)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             hatch="////",
        #             linewidth=0.6
        #         )
        #     else:
        #         ax.broken_barh(
        #             [(machine_start, machine_end-machine_start)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             linewidth=0.6
        #         )
        #         ax.broken_barh(
        #             [(machine_end, worker_end-machine_end)],
        #             (y - proc_h / 2, proc_h),
        #             facecolors=c,
        #             edgecolors="black",
        #             hatch="--",
        #             linewidth=0.6,
        #             alpha=0.5
        #             )

                

        queue_start = r.get("queue_start")
        queue_end = r.get("queue_end")
        if queue > 0:
            ax.broken_barh(
                [(queue_start, queue_end-queue_start)],
                (y - thin_h / 2, thin_h),
                facecolors="lightgray",
                edgecolors="black",
                hatch="////",
                linewidth=0.5
            )
            
        transit_start = r.get("transit_start")
        transit_end = r.get("transit_end")
        if transit > 0:
            ax.broken_barh(
                [(transit_start, transit_end-transit_start)],
                (y - thin_h / 2, thin_h),
                facecolors="gray",
                edgecolors="black",
                hatch="xxx",
                linewidth=0.5
            )
        if machine_active:
            ax.text(
                start + setup + max(proc,0) / 2,
                y,
                r.get(f"label_worker{label}", f'J{r["job"]}-O{r["operation"]}'),
                va="center",
                ha="center",
                fontsize=fs,
                fontweight="bold",
                linespacing=line_spacing,
                bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=0.3)
            )

    ax.set_xlim(-30, min(makespan+190,PLOT_LIMIT))
    ax.set_xticks(np.arange(0, min(makespan + 10,PLOT_LIMIT), 30))
    ax.tick_params(axis='x', labelsize=fs * 2)
    ytick_labels = sorted(ypos.keys())
    ytick_positions = [ypos[k] for k in ytick_labels]
    #ytick_positions = [ypos[k] for k in sorted(ypos.keys())]
    #ytick_labels = [machines[k] for k in sorted(ypos.keys())]
    ax.set_yticks(ytick_positions, ytick_labels, fontsize=fs*2)
    ax.tick_params(axis='both', which='major', labelsize=fs*2)
    ax.set_xlabel("Time", fontsize=fs*3)
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    ax.set_ylabel("Machine", fontsize=fs*3)
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)

    legend_handles = [
    Patch(facecolor="darkgray", edgecolor="black", label="Setup / changeover"),
    Patch(facecolor="tab:blue", edgecolor="black", label="Processing (same job keeps same color)"),
    Patch(facecolor="tab:blue", edgecolor="black", hatch="////",alpha=0.5, label="Processing (only machine)"),
    Patch(facecolor="tab:blue", edgecolor="black", hatch="--",alpha=0.5, label="Processing (only worker)"),
    Patch(facecolor="lightgray", edgecolor="black", hatch="////", label="Queue / waiting time"),
    Patch(facecolor="gray", edgecolor="black", hatch="xxx", label="Cleaning / transit time")
    ]
    
    ax.legend(
        handles=legend_handles,
        loc="upper right",
        fontsize=fs*2,
        frameon=True
        )   
    return fig, ax
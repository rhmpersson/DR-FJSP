# -*- coding: utf-8 -*-
"""
Created on Wed Apr 22 12:19:32 2026

@author: ex-robin.persson
"""
import pandas as pd
import numpy as np
from config import  TUNING_RUNS_DIR, TUNING_SUMMARIES_DIR
from pathlib import Path
import seaborn as sns
import matplotlib.pyplot as plt
import matplotlib as mpl
from pathlib import Path
from datetime import datetime

def extract_checkpoints(run_df, checkpoints):
    out = []
    for c in checkpoints:
        idx = (run_df["eval_frac"] - c).abs().idxmin()
        row = run_df.loc[idx]
        row = row.copy()
        row["checkpoint"] = c
        out.append(row)
    return pd.DataFrame(out)
# Settings
sns.set_theme(
    context="paper",
    style="whitegrid",
    palette="colorblind",
    font="serif",
    rc={
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "font.size": 9,
        "axes.labelsize": 9,
        "axes.titlesize": 10,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "legend.title_fontsize": 8,
        "axes.linewidth": 0.8,
        "grid.linewidth": 0.5,
        "lines.linewidth": 1.5,
        "lines.markersize": 4,
    }
)

color_palette='colorblind'
# norm = mpl.colors.Normalize(vmin=min(cx_order), vmax=max(cx_order))
# cmap = sns.color_palette("tab10", as_cmap=True)  # likely close to your plot

# palette = {v: cmap(norm(v)) for v in cx_order}
sns.set_theme(style="whitegrid")


file_date = "2026-06-08"
file_experiment = "ga_Mutation_1_seed_no_mac_wac_crossover_run_1"
const_pop = 25
const_pressure = 6
const_cx = 0.2
const_mut = 0.8 
path = TUNING_SUMMARIES_DIR / file_date / file_experiment
filename = path / "history.parquet"
df_his=pd.read_parquet(filename)
filename = TUNING_SUMMARIES_DIR / file_date / file_experiment/ "results.parquet"
df_res=pd.read_parquet(filename)

df_his["n_eval"] = (df_his["gen"] + 1) * df_his["pop_size"]
df_his["eval_frac"] = df_his["n_eval"] / df_his["evaluation_budget"]
df_his['lateness_base']= df_his['best_lateness']-df_his['best_lateness_diff']
df_his['lateness_rpd']=100*(df_his['best_lateness_diff']-df_his['lateness_base'])/df_his['lateness_base'].abs()
checkpoints = np.array([0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0])



#Datafraame for checkpoints
df_cp = (
    df_his
    .sort_values("n_eval")
    .groupby("global_run_id", group_keys=False)
    .apply(lambda g: extract_checkpoints(g, checkpoints))
)   
group_cols = ["objective_mode", "pop_size", "pressure", "cx_prob", "mut_prob"]

#Summary for results
summary = (
    df_res.groupby(group_cols)
    .agg(
        n_runs=("best_f", "size"),
        best_f_mean=("best_f", "mean"),
        best_f_median=("best_f", "median"),
        best_f_std=("best_f", "std"),
        best_f_min=("best_f", "min"),
        runtime_mean=("runtime_sec", "mean"),
        runtime_median=("runtime_sec", "median"),
    )
    .reset_index()
)

summary["score"] = (
    summary["best_f_median"]
    + 0.1 * summary["best_f_std"]
)

#Investigate instance variation
instance_summary = (
    df_res.groupby(
        ["instance", "objective_mode", "pop_size", "pressure", "cx_prob", "mut_prob"]
    )
    .agg(
        best_f_median=("best_f", "median"),
        runtime_mean=("runtime_sec", "mean"),
    )
    .reset_index()
)

param_summary = (
    instance_summary.groupby(
        ["objective_mode", "pop_size", "pressure", "cx_prob", "mut_prob"]
    )
    .agg(
        instance_best_median_mean=("best_f_median", "mean"),
        instance_best_median_std=("best_f_median", "std"),
        instance_runtime_mean=("runtime_mean", "mean"),
    )
    .reset_index()
)


# Build once to aggregate all history
plot_his = df_his.copy()

plot_his["eval_pct"] = (plot_his["eval_frac"] * 100).round(1)

df_filtered = plot_his[
    (df_his["pressure"] == const_pressure) &
    (df_his["mut_prob"] == const_mut) &
    (df_his["cx_prob"] == const_cx)
]

#Make dataframes fro each plot (lineplot)
curve_pop = (
    df_filtered
    .groupby(["eval_pct", "pop_size"], as_index=False)
    .agg(
        median_lateness=("best_lateness_diff", "median"),
        mean_lateness=("best_lateness_diff", "mean"),
        std_lateness=("best_lateness_diff", "std"),
        n=("best_lateness_diff", "size"),
    )
)

plot_his = df_his.copy()
plot_his["eval_pct"] = (plot_his["eval_frac"] * 100).round(1)
df_filtered = plot_his[
    (plot_his["pressure"].astype(int) == const_pressure) &
    (np.isclose(plot_his["mut_prob"].astype(float), const_mut)) &
    (plot_his["pop_size"].astype(int) == const_pop)
    ]

curve_cx = (
    df_filtered
    .groupby(["eval_pct", "cx_prob"], as_index=False)
    .agg(
        median_lateness=("best_lateness_diff", "median"),
        mean_lateness=("best_lateness_diff", "mean"),
        std_lateness=("best_lateness_diff", "std"),
        n=("best_lateness_diff", "size"),
    )
)
# curve_cx["cx_prob"] = pd.Categorical(
#     curve_cx["cx_prob"],
#    # categories=[0, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
#     ordered=True
# )




curve_mut = (
    plot_his
    .groupby(["eval_pct", "mut_prob"], as_index=False)
    .agg(
        median_lateness=("best_lateness_diff", "median"),
        mean_lateness=("best_lateness_diff", "mean"),
        std_lateness=("best_lateness_diff", "std"),
        n=("best_lateness_diff", "size"),
    )
)

df_filtered = plot_his[
    (df_his["pop_size"] == const_pop) &
    (df_his["mut_prob"] == const_mut) &
    (df_his["cx_prob"] == const_cx)
]

curve_pres = (
    df_filtered
    .groupby(["eval_pct", "pressure"], as_index=False)
    .agg(
        median_lateness=("best_lateness_diff", "median"),
        mean_lateness=("best_lateness_diff", "mean"),
        std_lateness=("best_lateness_diff", "std"),
        n=("best_lateness_diff", "size"),
    )
)

#Tournament size lineplot
plot_his = df_his.copy()
plot_his["eval_pct"] = (plot_his["eval_frac"] * 100).round(1)
df_filtered = plot_his[
    (df_his["pop_size"] == const_pop) &
    (df_his["mut_prob"] == const_mut) &
    (df_his["cx_prob"] == const_cx)
]

df_his["eval_pct"] = (df_his["eval_frac"] * 100).round(1)
df_pressure_curve = (
    df_filtered
    .assign(eval_pct=(df_his["eval_frac"] * 100))
    .groupby(["pressure", "eval_pct"], as_index=False)
    .agg(median_lateness=("best_lateness_diff", "median"))
)

#%%osc/mac/wac mutprob
seg_summary = (
    df_res
    .groupby(["mut_prob","osc_prob", "mac_prob", "wac_prob"], as_index=False)
    .agg(
        median_f=("best_f", "median"),
        std_f=("best_f", "std"),
        n=("best_f", "size"),
    )
    .sort_values("median_f")
)

curve_seg = (
    df_his
    .assign(eval_pct=(df_his["eval_frac"] * 100).round(1))
    .groupby(["eval_pct","mut_prob", "osc_prob", "mac_prob", "wac_prob"], as_index=False)
    .agg(median_lateness=("best_lateness_diff", "median"))
)
top_configs = seg_summary.sort_values("median_f").head(8)

df_top = df_his.merge(
    top_configs[["mut_prob","osc_prob", "mac_prob", "wac_prob"]],
    on=["mut_prob","osc_prob", "mac_prob", "wac_prob"],
    how="inner"
)

df_top["Mutation config"] = (
    "$p_{mut}=" + df_top["mut_prob"].astype(str)
    +r", p_{osc}=" + df_top["osc_prob"].astype(str)
    + r", p_{mac}=" + df_top["mac_prob"].astype(str)
    + r", p_{wac}=$" + df_top["wac_prob"].astype(str)
)

curve_top = (
    df_top
    .assign(eval_pct=(df_top["eval_frac"] * 100).round(1))
    .groupby(["eval_pct", "Mutation config"], as_index=False)
    .agg(median_lateness=("best_lateness_diff", "median"))
)


#Checkpoint boxplot
plt.figure()
sns.boxplot(data=df_cp, x="pop_size", y="best_lateness_diff", hue="checkpoint",palette=color_palette)

#Populattion pressure interaction
df_agg = (
    df_res.groupby(["seed", "pop_size", "pressure"])
      .agg(mean_rpd=("best_f", "mean"))
      .reset_index()
)

plt.figure()
sns.boxplot(
    data=df_agg,
    x="pressure",
    y="mean_rpd",
    hue="pop_size"
)

#Mutation configuraation lineplot
plt.figure()
ax=sns.lineplot(
    data=curve_top,
    x="eval_pct",
    y="median_lateness",
    hue="Mutation config",
    errorbar=None,
    palette=color_palette,
)
#plt.ylim(-3000, 0)
handles, labels = ax.get_legend_handles_labels()

ax.legend(
    title=r"Mutation configuration",
    loc="upper right",
    frameon=True,
    handlelength=1.5,
    fontsize = 8,
    title_fontsize=10
)


ax.set_xlabel(r"Evaluation budget used (%)")
ax.set_ylabel(r"Median best $\Delta L$")
ax.set_xlim(0, 100)
ax.minorticks_on()
ax.grid(True, which="major", linewidth=0.6, alpha=0.55)
ax.grid(True, which="minor", linewidth=0.3, alpha=0.35)
sns.despine()
fig = ax.get_figure()
fig.tight_layout()

fig = ax.get_figure()
fig.tight_layout()


fig.savefig(path /'figures'/"mut_config_lateness.pdf", dpi=300, bbox_inches="tight")


#%%

#Population size lineplot
plt.figure()
ax=sns.lineplot(
    data=curve_pop,
    x="eval_pct",
    y="median_lateness",
    hue="pop_size",
    estimator="median",
    palette=color_palette,
    
)


handles, labels = ax.get_legend_handles_labels()

ax.legend(title=r"$N$", bbox_to_anchor=(1.02, 1), loc="upper left")
ax.set_xlabel(r"Evaluation budget used (%)")
ax.set_ylabel(r"Median best $\Delta L$")

ax.set_xlim(0, 100)
ax.minorticks_on()
ax.grid(True, which="major", linewidth=0.6, alpha=0.55)
ax.grid(True, which="minor", linewidth=0.3, alpha=0.35)
sns.despine()
fig = ax.get_figure()
fig.tight_layout()

fig = ax.get_figure()
fig.tight_layout()

fig.savefig(path /'figures'/"pop_size_lateness.pdf", dpi=300, bbox_inches="tight")


#Crosover probaility lineplot
plt.figure()
ax=sns.lineplot(
    data=curve_cx,
    x="eval_pct",
    y="median_lateness",
    hue="cx_prob",
   # palette=palette,
    errorbar=None,
    palette=color_palette,

)

handles, labels = ax.get_legend_handles_labels()
ax.legend(handles, labels, title=r"$c_p$", frameon=True)
ax.legend(title=r"$c_p$", bbox_to_anchor=(1.02, 1), loc="upper left")

ax.set_xlabel(r"Evaluation budget used (%)")
ax.set_ylabel(r"Median best $\Delta L$")
ax.set_xlim(0, 100)
ax.grid(True, alpha=0.35)
ax.minorticks_on()
ax.grid(True, which="major", linewidth=0.6, alpha=0.55)
ax.grid(True, which="minor", linewidth=0.3, alpha=0.35)
sns.despine()
fig = ax.get_figure()
fig.tight_layout()
fig.savefig(path /'figures'/"cx_prob_lateness_wac_mac.pdf", bbox_inches="tight")
fig.savefig(path /'figures'/"cx_prob_lateness_no_wac_mac_uniform_seed.pdf", dpi=300, bbox_inches="tight")


#Mutation probability lineplot
plt.figure()
ax=sns.lineplot(
    data=curve_mut,
    x="eval_pct",
    y="median_lateness",
    hue="mut_prob",
    estimator="median",
    palette=color_palette,

)
handles, labels = ax.get_legend_handles_labels()
ax.legend(handles, labels, title=r"Mutation configuration", frameon=True)
ax.legend(title="Mutation\nprobability $p_{mut}$", bbox_to_anchor=(1.02, 1), loc="upper left")

ax.set_xlabel(r"Evaluation budget used (%)")
ax.set_ylabel(r"Median best $\Delta L$")
ax.set_xlim(0, 100)
ax.grid(True, alpha=0.35)
ax.minorticks_on()
ax.grid(True, which="major", linewidth=0.6, alpha=0.55)
ax.grid(True, which="minor", linewidth=0.3, alpha=0.35)
sns.despine()
fig = ax.get_figure()
fig.tight_layout()


plt.xlabel("Evaluation budget used (%)")
plt.ylabel("Median best lateness difference")
fig.savefig(path /'figures'/"mut_prob_lateness_wac_mac.pdf", bbox_inches="tight")
fig.savefig(path /'figures'/"mut_prob_lateness_no_wac_mac_uniform_seed.pdf", dpi=300, bbox_inches="tight")

plt.figure(figsize=(6, 4))
ax = sns.lineplot(
    data=curve_pres,
    x="eval_pct",
    y="median_lateness",
    hue="pressure",
    errorbar=None,
    palette="colorblind",
)

ax.legend(title=r"$s$", frameon=False)

handles, labels = ax.get_legend_handles_labels()
ax.legend(handles, labels, title="Tournament\nsize", frameon=True)
ax.legend(title=r"$s$", bbox_to_anchor=(1.02, 1), loc="upper left")

ax.set_xlabel(r"Evaluation budget used (%)")
ax.set_ylabel(r"Median best $\Delta L$")
ax.set_xlim(0, 100)
ax.grid(True, alpha=0.35)
ax.minorticks_on()
ax.grid(True, which="major", linewidth=0.6, alpha=0.55)
ax.grid(True, which="minor", linewidth=0.3, alpha=0.35)
sns.despine()
fig = ax.get_figure()
fig.tight_layout()

fig.savefig(path /'figures'/"pressure_lateness_no_wac_mac.pdf", bbox_inches="tight")
fig.savefig(path /'figures'/"pressure_lateness_no_wac_mac.pdf", dpi=300, bbox_inches="tight")

#%%Savingplots
# #Make this read saved df, csv, json and analyse and save figures

# ts = datetime.now().strftime("%Y%m%d_%H%M")

# out_dir = TUNING_SUMMARIES_DIR / "2026-04-22" / "figures"
# out_dir.mkdir(parents=True, exist_ok=True)
# sns.set_theme(style="whitegrid")
# # --- Marginal plots ---
# plt.figure()
# sns.boxplot(data=df_res, x="pop_size", y="best_f")
# plt.title("Effect of Population Size")
# plt.savefig(out_dir / f"box_pop_size_{ts}.png")

# plt.figure()
# sns.boxplot(data=df_res, x="pressure", y="best_f")
# plt.title("Effect of Pressure")
# plt.savefig(out_dir / f"box_pressure_{ts}.png")


# plt.figure()
# sns.boxplot(data=df_res, x="mut_prob", y="best_f")
# plt.title("Effect of Mutation Probability")
# plt.savefig(out_dir / f"box_prob_{ts}.png")


# # --- Interaction plots ---
# plt.figure()
# sns.boxplot(data=df_res, x="pop_size", y="best_f", hue="pressure")
# plt.title("Pop Size vs Pressure")
# plt.savefig(out_dir / f"box_pop_pressure_{ts}.png")


# plt.figure()
# sns.boxplot(data=df_res, x="pop_size", y="best_f", hue="mut_prob")
# plt.title("Pop Size vs Mutation Prob")
# plt.savefig(out_dir / f"box_pop_prob_{ts}.png")


# plt.figure()
# sns.boxplot(data=df_res, x="pressure", y="best_f", hue="mut_prob")
# plt.title("Pressure vs Mutation Prob")
# plt.savefig(out_dir / f"box_pressure_prob_{ts}.png")

# plt.figure()
# sns.boxplot(data=df_res, x="cx_prob", y="best_f", hue="mut_prob")
# plt.title("Cx Prob vs Mutation Prob")
# plt.savefig(out_dir / f"box_cx_prob_{ts}.png")


# plt.figure()
# sns.boxplot(data=df_res, x="cx_prob", y="best_f", hue="pop_size")
# plt.title("Cx_prob vs Pop Size ")
# plt.savefig(out_dir / f"box_cx_pop_size_{ts}.png")

# # --- Point plot (median trends) ---
# plt.figure()
# sns.pointplot(
#     data=df_res,
#     x="pressure",
#     y="best_f",
#     hue="pop_size",
#     estimator="median",
# )
# plt.title("Median Performance: Pressure vs Pop Size")
# plt.savefig(out_dir / f"point_pressure_pop_{ts}.png")

    
# df_res["instance"] = df_res["instance"].astype(str)
# df_his["instance"] = df_his["instance"].astype(str)
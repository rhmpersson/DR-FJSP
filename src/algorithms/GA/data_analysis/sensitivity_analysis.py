# -*- coding: utf-8 -*-
"""
Created on Sun May 31 18:46:25 2026

@author: ex-robin.persson
"""

import pandas as pd
import numpy as np
from config_new import  TUNING_RUNS_DIR, TUNING_SUMMARIES_DIR
from pathlib import Path
import seaborn as sns
import matplotlib.pyplot as plt
from config import  TUNING_RUNS_DIR, TUNING_SUMMARIES_DIR
import statsmodels.api as sm
from statsmodels.formula.api import ols
def sci(x):
    if abs(x) < 1e4:
        return f"{x:.2f}"
    mant, exp = f"{x:.2e}".split("e")
    return rf"${mant}\times10^{{{int(exp)}}}$"
name_map = {
    "C(pop_size)": "Population size $N$",
    "C(pressure)": "Tournament pressure $s$",
    "C(mac_wac)": "MAC/WAC crossover",
    "C(cx_prob)": r"Crossover probability ($c_p$)",
    "C(mac_wac):C(cx_prob)": r"MAC/WAC $\times$ $c_p$",
    "C(seed_strat)": "Seeding strategy",
    "Residual": "Residual"
}
file_date = "2026-06-01"
file_experiment = "ga_Interaction_1_seed_mac_wac_crossover_run_1"
path = TUNING_SUMMARIES_DIR / file_date / file_experiment
filename = path / "history.parquet"
df_his=pd.read_parquet(filename)
df_his["n_eval"] = (df_his["gen"] + 1) * df_his["pop_size"]
df_his["eval_frac"] = df_his["n_eval"] / df_his["evaluation_budget"]
df_his['lateness_base'] = df_his['best_lateness']-df_his['best_lateness_diff']
df_his['lateness_rpd'] = 100*(df_his['best_lateness_diff']-df_his['lateness_base'])/df_his['lateness_base'].abs()
df_his['seed_strat'] = 1
df_his['mac_wac'] = 1
df_1seed_mw=df_his.copy()

df_final_1seed_mw = (
    df_1seed_mw.sort_values("gen")
      .groupby(["instance",
                "pop_size",
                "cx_prob",
                "pressure",
                "seed"])
      .tail(1)
)
df_40_final_1seed_mw = (
    df_his[df_his["eval_frac"] >= 0.4]
    .sort_values("eval_frac")
    .groupby([
        "instance",
        "pop_size",
        "cx_prob",
        "pressure",
        "seed"
    ])
    .head(1)
)


file_date = "2026-05-24"
file_experiment = "ga_Interaction_1_seed_NO_mac_wac_crossover_run_1"
path = TUNING_SUMMARIES_DIR / file_date / file_experiment
filename = path / "history.parquet"
df_his=pd.read_parquet(filename)
df_his["n_eval"] = (df_his["gen"] + 1) * df_his["pop_size"]
df_his["eval_frac"] = df_his["n_eval"] / df_his["evaluation_budget"]
df_his['lateness_base'] = df_his['best_lateness']-df_his['best_lateness_diff']
df_his['lateness_rpd'] = 100*(df_his['best_lateness_diff']-df_his['lateness_base'])/df_his['lateness_base'].abs()
df_his['seed_strat'] = 1
df_his['mac_wac'] = 0
df_1seed=df_his.copy()

df_final_1seed = (
    df_1seed.sort_values("gen")
      .groupby(["instance",
                "pop_size",
                "cx_prob",
                "pressure",
                "seed"])
      .tail(1)
)
df_40_final_1seed = (
    df_his[df_his["eval_frac"] >= 0.4]
    .sort_values("eval_frac")
    .groupby([
        "instance",
        "pop_size",
        "cx_prob",
        "pressure",
        "seed"
    ])
    .head(1)
)


file_date = "2026-05-23"
file_experiment = "ga_Interaction_prop_seed_NO_mac_wac_crossover_no_dup_elim_run_1"
path = TUNING_SUMMARIES_DIR / file_date / file_experiment
filename = path / "history.parquet"
df_his=pd.read_parquet(filename)
df_his["n_eval"] = (df_his["gen"] + 1) * df_his["pop_size"]
df_his["eval_frac"] = df_his["n_eval"] / df_his["evaluation_budget"]
df_his['lateness_base'] = df_his['best_lateness']-df_his['best_lateness_diff']
df_his['lateness_rpd'] = 100*(df_his['best_lateness_diff']-df_his['lateness_base'])/df_his['lateness_base'].abs()

df_his['seed_strat'] = 2
df_his['mac_wac'] = 0
df_uni_seed=df_his.copy()

df_final_uni  = (
    df_uni_seed.sort_values("gen")
      .groupby(["instance",
                "pop_size",
                "cx_prob",
                "pressure",
                "seed"])
      .tail(1)
)
df_40_final_uni = (
    df_his[df_his["eval_frac"] >= 0.4]
    .sort_values("eval_frac")
    .groupby([
        "instance",
        "pop_size",
        "cx_prob",
        "pressure",
        "seed"
    ])
    .head(1)
)

file_date = "2026-05-22"
file_experiment = "ga_Interaction_prop_seed_mac_wac_crossover_no_dup_elim_run_1"
path = TUNING_SUMMARIES_DIR / file_date / file_experiment
filename = path / "history.parquet"
df_his=pd.read_parquet(filename)
df_his["n_eval"] = (df_his["gen"] + 1) * df_his["pop_size"]
df_his["eval_frac"] = df_his["n_eval"] / df_his["evaluation_budget"]
df_his['lateness_base'] = df_his['best_lateness']-df_his['best_lateness_diff']
df_his['lateness_rpd'] = 100*(df_his['best_lateness_diff']-df_his['lateness_base'])/df_his['lateness_base'].abs()

df_his['seed_strat'] = 2
df_his['mac_wac'] = 1
df_uni_seed_mw=df_his.copy()

df_final_uni_mw  = (
    df_uni_seed_mw.sort_values("gen")
      .groupby(["instance",
                "pop_size",
                "cx_prob",
                "pressure",
                "seed"])
      .tail(1)
)
df_40_final_uni_mw = (
    df_his[df_his["eval_frac"] >= 0.4]
    .sort_values("eval_frac")
    .groupby([
        "instance",
        "pop_size",
        "cx_prob",
        "pressure",
        "seed"
    ])
    .head(1)
)

df_all = pd.concat(
    [df_final_1seed,df_final_1seed_mw, df_final_uni,df_final_uni_mw ],
    ignore_index=True
)
df_40_all = pd.concat(
    [df_40_final_1seed,df_40_final_1seed_mw, df_40_final_uni,df_40_final_uni_mw ],
    ignore_index=True
)

model = ols(
    """
    best_lateness_diff 
    ~ C(pop_size)  + 
    C(pressure)+
    C(mac_wac)+
    + C(mac_wac)*C(cx_prob) +
    C(seed_strat)+
    C(instance_label)
    """,
    data=df_all
).fit()

anova_table = sm.stats.anova_lm(model, typ=2)
#print("ANOVA table:")
#print(anova_table)
anova = sm.stats.anova_lm(model, typ=2)


anova["variance_pct"] = (
100 * anova["sum_sq"] / anova["sum_sq"].sum()
)
anova = anova.sort_values("variance_pct", ascending=False)
eta_sq = anova["sum_sq"] / anova["sum_sq"].sum()
eta_sq.name = 'all'
result = (
    anova[["sum_sq", "variance_pct","PR(>F)"]]
    .rename(columns={
        "sum_sq": "SS",
        "variance_pct": "Variance (%)",
        "p-value":"PR(>F)"
        
    })
    .sort_values("Variance (%)", ascending=False)
)
result_latex = result.copy()
result_latex["SS"] = result_latex["SS"].apply(sci)
result_latex["Variance (%)"] = result_latex["Variance (%)"].map("{:.2f}".format)
result_latex["PR(>F)"] = result_latex["PR(>F)"].map(
    lambda x: "" if pd.isna(x) else f"{x:.2f}"
)
result_latex = result_latex.rename(index=name_map)

print(result_latex.round({
    "Variance (%)": 2,
     "PR(>F)":2
}).to_latex(escape=False,float_format="%.2f"))


# print(eta_sq)
# print("Regression model:")
# print(model.summary())
instances = ['A','B','C','D','E','F']
eta_results = []
p_table = pd.DataFrame()
summary_table=pd.DataFrame()
for instance in instances:
    df_A = df_all[df_40_all["instance_label"] == instance]
       
    model = ols(
        """
        best_lateness_diff 
        ~ C(pop_size)  + 
        C(pressure)+
        C(mac_wac)+
        + C(mac_wac)*C(cx_prob) +
        C(seed_strat)
        """,
        data=df_A
    ).fit()
    
    anova_table = sm.stats.anova_lm(model, typ=2)
    #print("ANOVA table:")
    #print(anova_table)
    anova = sm.stats.anova_lm(model, typ=2)

    anova["variance_pct"] = (
    100 * anova["sum_sq"] / anova["sum_sq"].sum()
)
    anova = anova.sort_values("variance_pct", ascending=False)


    
    result = (
    anova[["sum_sq", "variance_pct","PR(>F)"]]
    .rename(columns={
        "sum_sq": "SS",
        "variance_pct": "Variance (%)",
        "p-value":"PR(>F)"
    })
    .sort_values("Variance (%)", ascending=False)
)
    result_latex = result.copy()
    result_latex["SS"] = result_latex["SS"].apply(sci)
    result_latex["Variance (%)"] = result_latex["Variance (%)"].map("{:.2f}".format)
    result_latex["PR(>F)"] = result_latex["PR(>F)"].map(
        lambda x: "" if pd.isna(x) else f"{x:.2f}"
    )

    result_latex = result_latex.rename(index=name_map)
    print(result_latex.round({
        "Variance (%)": 2,
         "PR(>F)":2
    }).to_latex(escape=False,float_format="%.2f"))

    eta_sq = anova["sum_sq"] / anova["sum_sq"].sum()
    eta_sq.name = instance

    eta_results.append(eta_sq)
    summary_table = pd.concat(
        [summary_table, eta_sq],
        axis=1
    )
    pvals = anova["PR(>F)"]
    pvals.name = instance
    
    p_table = pd.concat(
        [p_table, pvals],
        axis=1
    )
    
summary_table=summary_table*100
summary_table["Mean"] = summary_table.mean(axis=1)

summary_table = summary_table[
    ["Mean"] + list(instances)
]

p_table = p_table.rename(index=name_map)
summary_table = summary_table.rename(index=name_map)

print(summary_table.round(2).to_latex(escape=False,float_format="%.2f"))

print(p_table.round(2).to_latex(escape=False,float_format="%.2f"))
#     print(eta_sq)
#     print("Regression model:")
#     print(model.summary())
    
# df_eta = pd.concat(eta_results, axis=1).T
# df_eta.loc["Mean"] = df_eta.mean()
# print(df_eta.to_string())

    # from statsmodels.formula.api import mixedlm
    
    
    # model = mixedlm(
    #     "best_lateness_diff ~ cx_prob + pressure + seed",
    #     data=df_A,
    #    # groups=df_final["instance"]
    # ).fit()
    
    # print(model.summary())
"""Frozen comparison roster and deterministic decision, shared by all modes."""
from __future__ import annotations
import math

ORIGINS = (("ncp","2021-09-30"), ("ncp","2022-09-30"),
           ("marand","2020-03-01"), ("marand","2021-02-24"))
M = ("net","step")
EPS = 1e-10
BASE = tuple("zero last season season2 median ridge hgb local r_self r_near r_shuffle139 r_shuffle274 r_far r_wide r_smooth r_clean r_smooth139 r_clean139 r_smooth274 r_clean274 res_self res_near res_shuffle139 res_shuffle274 gt_off gt_self gt_near gt_shuffle139 gt_shuffle274 gt_far gt_coords_off gt_coords_near".split())
OTHER = tuple("add_block F.L F.G F.LC F.R F.RM F.Z P00 P10 P01 P11 shrink46 real.g25.L F.S".split())
PROBES = ("D.L","D.LM","D.LC","D.G")
CANDIDATE = "F.LM"
REFS = BASE + OTHER
OUTPUTS = (CANDIDATE, *REFS, *PROBES)
ONE = {*BASE[:24], "add_block", "F.R", "shrink46"}
SEQUENCE = tuple("preflight seal_models seal_ncp_1 seal_marand_1 seal_ncp_2 seal_marand_2 seal_all score_once audit report_all".split())
SECOND = [["F.LM","F.L"],["F.LM","F.G"],["F.LC","F.L"],["F.G","F.LC"],["F.G","F.L"],["F.LM","F.S"],["D.G","D.L"],["D.LM","D.L"],["D.LM","D.G"],["D.LC","D.L"],["D.G","D.LC"],["real.g25.L","F.L"],["F.LM","F.RM"]]


def need(ok, why: str) -> None:
    if not ok:
        raise ValueError(why)


def closed(cfg: dict) -> None:
    """Check the original local design as data. Its historical switches stay disabled."""
    need(cfg["id"]=="InSAR-STFormer-413-H4-v1" and cfg["status"]=="local_design_only" and
         all(cfg[k] is False for k in ("test_enabled","raw_access","exogenous",
                                        "spatial_holdout","release")), "Scope is closed")
    p = cfg["primary"]
    need(p["candidate"]==CANDIDATE and tuple(p["controls_43"])==BASE and
         tuple(p["controls_other"])==OTHER and tuple(p["metrics"])==M and p["eps_mm"]==EPS
         and p["rule"]=="all_controls_both_metrics_both_origins_per_source_and_both_sources"
         and p["no_substitution"] is True and len(set(OUTPUTS))==51, "Primary definition")
    need(cfg["secondary"]==dict(extra=list(PROBES),comparisons=SECOND,can_rescue_primary=False)
         and all(x in OUTPUTS and y in OUTPUTS and x!=y for x,y in SECOND), "Secondary family")
    need(tuple(cfg["schedule"])==SEQUENCE and cfg["coverage"]==dict(n=500,blocks=4,
         per_block=25,small_block_guard=9), "Order or support")
    need(cfg["training"]["seeds"]==[42,123,2026] and cfg["training"]["updates"]==96 and
         cfg["history"]==dict(days=720,step_days=90,horizons=4,delay_days=0,max_gap_days=90,
             complete=True,block_pixels=25,frozen_prefix=True,refit_validation=False,
             online_updates=False), "Frozen training")
    need(cfg["sensitivity"]==dict(draws=2000,seed=4300,quantiles=[.025,.975],
         mm=[.001,.01,.1],percent=.1,interpretation="descriptive_only"),"Sensitivity")
    need(set(cfg["datasets"])=={"ncp","marand"} and tuple((s,t[1]) for s in ("ncp","marand")
         for t in cfg["datasets"][s]["calendar"] if t[0]=="validation")==ORIGINS,
         "Development calendar changed")


def decision(diffs: dict, eligible: bool) -> str:
    """One product with two anonymous windows. An AND gate, no imputation."""
    if eligible is False:
        return "indeterminate"
    need(eligible is True and set(diffs)==set(REFS), "Every reference required")
    for v in diffs.values():
        need(len(v)==2 and all(len(row)==2 and all(type(x) in (float,int) and math.isfinite(x)
             for x in row) for row in v), "Two paired origins and metrics required")
    return "pass" if all(x>EPS for v in diffs.values() for row in v for x in row) else "fail"


def combine(a: str, b: str) -> str:
    """The joint condition requires adequate data in both regions."""
    need({a, b} <= {"pass", "fail", "indeterminate"}, "Unknown status")
    if "indeterminate" in (a, b):
        return "indeterminate"
    return "pass" if (a, b) == ("pass", "pass") else "fail"

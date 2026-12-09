"""Model v8: discrete-event simulation with the daily S-DABT integer program (docs/model_v8.md).

Calibrated on CPython after the S-DABT cleaning rule (results/v8_calibration.json, analysis_v8/calibrate8.py):
true service times are log-normal truncated at the cleaning threshold (Q3 + 1.5 IQR = 95.7 days); horizon L = 18 days.
Classifier confusion matrices for type and urgency come from v5 / v6 (analysis_v7/sim.py).

Every day the planner solves DayIP over the horizon of L days and commits every planned assignment (S-DABT section 4.5,
steps 3-5): the issue joins the queue of the chosen slot, and the IP of the next day covers only new and still
unassigned issues. Execution is work-conserving: a slot starts the next committed issue as soon as it is free; the
planner knows only estimates (an issue running longer than estimated is expected to end tomorrow).

Common random numbers: in a replication every issue has the same arrival, true and observed labels and uniform u under
every policy; its time with assignee d is the u-quantile of the truncated log-normal of the pair (d, true type).
Policy: labels in {none (original S-DABT), zero-shot, trained, perfect} and lam in [0, 1] (epsilon-constraint level).
"""
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis_v7"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim as v7  # noqa: E402  (confusion matrices only)
from daily_ip import DayIP  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CAL = json.loads((ROOT / "results" / "v8_calibration.json").read_text())
TYPES, PEOPLE = CAL["types"], CAL["assignees"]
ND, NT = len(PEOPLE), len(TYPES)
TRUE_MED = np.array([[CAL["true_median_days"][d][t] for t in TYPES] for d in PEOPLE])
HIST_N = np.array([[CAL["history_counts"][d][t] for t in TYPES] for d in PEOPLE])
SLOTS = np.array([CAL["slots"][d] for d in PEOPLE])
SHARE = np.array([[CAL["suitability_share"][d][t] for t in TYPES] for d in PEOPLE])
RATES = np.array([[CAL["rates_per_day"][f"{t}|{u}"] for u in ("N", "S")] for t in TYPES])
SIGMA = CAL["sigma_log_days"]
THR = CAL["cleaning_threshold_days"]
L = CAL["horizon_L"]               # 18 days: ceil(Q3) of cleaned days, as the S-DABT horizon
ALPHA, FLOOR, K_SHRINK = 0.5, 0.1, 10


@dataclass
class Scen:
    labels: str = "perfect"        # how the planner sees urgency: none = original S-DABT (types from zero-shot)
    capacity: float = 1.0          # multiplier of the S-DABT slot estimate
    load: float = 1.0              # multiplier of the arrival rates
    history: float = 1.0
    urg_tpr: float = None          # optional urgency confusion matrix (P(flag | urgent), P(flag | normal)) instead of
    urg_fpr: float = None          # the matrix of `labels` (sensitivity runs, analysis_v8/checks8.py)
    service: str = "lognormal"     # lognormal | empirical (sensitivity of the service distribution)
    estimate: str = "median"       # planner's estimate of a pair's time: median | mean (sensitivity, analysis_v8/sens_final8.py)
    days: int = 730
    warmup: int = 180

    def slots(self):
        return np.maximum(1, np.floor(SLOTS * self.capacity + 0.5)).astype(int)


_RES_FILE = ROOT / "results" / "v8_log_residuals.csv"
RESID = np.sort(np.loadtxt(_RES_FILE, delimiter=",", skiprows=1)) if _RES_FILE.exists() else None
_CELL_FILE = ROOT / "results" / "v8_cell_days.json"
CELL_DAYS = ({tuple(k.split("|")): np.array(v) for k, v in json.loads(_CELL_FILE.read_text()).items()}
             if _CELL_FILE.exists() else {})


def true_time(d, t, u, service="lognormal"):
    """u-quantile of the service time of pair (d, t) truncated at THR: log-normal (median TRUE_MED[d, t], SIGMA), or
    service="empirical": median times exp of the empirical log residuals of the cleaned data (analysis_v8/residuals8.py);
    service="cell": the pair's own empirical distribution of cleaned days (pairs with < 5 rows: as "empirical")."""
    m = TRUE_MED[d, t]
    if service == "cell" and (PEOPLE[d], TYPES[t]) in CELL_DAYS:
        return np.quantile(CELL_DAYS[(PEOPLE[d], TYPES[t])], np.asarray(u, float))
    if service in ("empirical", "cell"):
        u = np.asarray(u, float)
        f = np.searchsorted(RESID, np.log(THR / m), side="right") / len(RESID)   # share of residuals below the cap
        return np.minimum(m * np.exp(np.quantile(RESID, u * f)), THR)
    return m * np.exp(SIGMA * norm.ppf(u * norm.cdf(np.log(THR / m) / SIGMA)))


def planner_estimates(rng, sc):
    """Shrunk medians or means (sc.estimate) the planner learns from a finite simulated history (counts as in the
    cleaned data); shrunk in logs towards the statistic of the type with the weight of K_SHRINK observations."""
    n = np.maximum(np.round(HIST_N * sc.history).astype(int), 0)
    samples = [[true_time(d, t, rng.random(n[d, t]), sc.service) for t in range(NT)] for d in range(ND)]
    stat = np.mean if sc.estimate == "mean" else np.median
    med = np.array([[stat(s) if len(s) else np.nan for s in row] for row in samples])
    tmed = np.array([stat(np.concatenate([samples[d][t] for d in range(ND)])) for t in range(NT)])
    lm = np.log(np.nan_to_num(np.clip(med, FLOOR, None), nan=1.0))
    return np.exp((n * lm + K_SHRINK * np.log(np.clip(tmed, FLOOR, None))) / (n + K_SHRINK))


def prepare(sc, seed):
    rng = np.random.default_rng(seed)
    c_hat = planner_estimates(rng, sc)
    out = [(day, t, u) for day in range(sc.warmup + sc.days) for t in range(NT) for u in range(2)
           for _ in range(rng.poisson(RATES[t, u] * sc.load))]
    lab = "zero-shot" if sc.labels == "none" else sc.labels
    # type is always predicted by the zero-shot classifier; only the urgency labels vary between scenarios
    m_t, m_u = v7.TYPE_M["text"], v7.URG_M[lab]
    if sc.urg_tpr is not None:
        m_u = np.array([[1 - sc.urg_fpr, sc.urg_fpr], [1 - sc.urg_tpr, sc.urg_tpr]])
    arr, tt, uu = (np.array([o[k] for o in out]) for k in range(3))
    iss = {"arr": arr, "t": tt, "u": uu,
           "ot": np.array([rng.choice(NT, p=m_t[t]) for t in tt]),
           "ou": np.array([rng.choice(2, p=m_u[u]) for u in uu]),
           "uq": rng.random(len(out))}
    return c_hat, iss


def run(sc, lam, seed, prepared=None, eps_days=None, policy="ip", return_flows=False):
    """policy: ip = daily S-DABT program (with the urgency criterion when labels are given);
    greedy = issues flagged urgent go first to the slot with the earliest planned start (ties: higher S-DABT value),
             the rest by the original S-DABT program (simple benchmark for the urgency criterion);
    history = no planning: assignee drawn in proportion to the historical counts of the true type, earliest free
              slot of that assignee (validation of the simulation against the data)."""
    c_hat, iss = prepared if prepared is not None else prepare(sc, seed)
    rng_h = np.random.default_rng(seed + 7919)
    slots = sc.slots()
    C = np.maximum(np.ceil(c_hat), 1).astype(int)                       # ND x NT integer days
    V = ALPHA * SHARE / SHARE.max(axis=0) + (1 - ALPHA) * C.min(axis=0) / C   # ND x NT, S-DABT (2a)
    use_urg = sc.labels != "none"
    n = len(iss["arr"])
    done = np.full(n, np.nan); start = np.full(n, np.nan); val = np.full(n, np.nan); assigned = np.full(n, np.nan)
    # one record per slot: running issue (index, start day, real end) and the queue of committed issues (S-DABT step 5)
    slot_dev = np.repeat(np.arange(ND), slots)
    running = [None] * len(slot_dev)
    queue = [[] for _ in slot_dev]
    unassigned, nxt, day, solves, overflow = [], 0, 0, 0, 0
    while nxt < n or unassigned or any(r is not None for r in running) or any(queue):
        for k, r in enumerate(running):                        # finished issues free their slot
            if r is not None and r[2] <= day:
                running[k] = None
        while nxt < n and iss["arr"][nxt] <= day:
            unassigned.append(nxt); nxt += 1
        if unassigned:
            # planner's view (estimates only): day from which each slot is free, relative to today
            free_from = np.zeros(len(slot_dev), dtype=int)
            for k in range(len(slot_dev)):
                t0 = float(day)
                if running[k] is not None:
                    i, s0, _ = running[k]
                    t0 = max(s0 + C[slot_dev[k], iss["ot"][i]], day + 1)   # overrun: expected to end tomorrow
                for i in queue[k]:
                    t0 += C[slot_dev[k], iss["ot"][i]]
                free_from[k] = math.ceil(t0) - day
            if policy == "history":
                p_dev = HIST_N / HIST_N.sum(axis=0)
                for i in unassigned:
                    d = rng_h.choice(ND, p=p_dev[:, iss["t"][i]])
                    k = min(np.flatnonzero(slot_dev == d), key=lambda kk: free_from[kk])
                    queue[k].append(i); free_from[k] += C[d, iss["ot"][i]]
                    assigned[i], val[i] = day, V[d, iss["ot"][i]]
                unassigned = []
            if policy == "greedy" and use_urg:
                for i in [i for i in unassigned if iss["ou"][i] == 1]:
                    o = iss["ot"][i]
                    best = min(((free_from[k], -V[slot_dev[k], o], k) for k in range(len(slot_dev))
                                if free_from[k] + C[slot_dev[k], o] <= L), default=None)
                    if best is not None:
                        k = best[2]; d = slot_dev[k]
                        queue[k].append(i); free_from[k] += C[d, o]
                        assigned[i], val[i] = day, V[d, o]
                unassigned = [i for i in unassigned if np.isnan(assigned[i])]
            # an issue whose estimate exceeds the horizon for every developer has no variable in the IP and would
            # wait forever; it goes to the developer with the shortest estimate, on that developer's earliest free slot
            for i in [i for i in unassigned if C[:, iss["ot"][i]].min() > L]:
                o = iss["ot"][i]; d = int(np.argmin(C[:, o]))
                k = min(np.flatnonzero(slot_dev == d), key=lambda kk: free_from[kk])
                queue[k].append(i); free_from[k] += C[d, o]
                assigned[i], val[i] = day, V[d, o]; overflow += 1
            unassigned = [i for i in unassigned if np.isnan(assigned[i])]
            a = np.array([[int(((slot_dev == d) & (free_from <= t)).sum()) for t in range(L)] for d in range(ND)])
            if unassigned and a.any():
                ot = iss["ot"][unassigned]
                ip_urg = use_urg and policy == "ip"
                ip = DayIP(C[:, ot].T, V[:, ot].T, a, (iss["ou"][unassigned] == 1) & ip_urg, L)
                x, _ = ip.solve(lam=lam, use_urgency=ip_urg, eps_days=eps_days)
                solves += 1
                k_sel = np.flatnonzero(x > 0.5)
                for k_var in k_sel[np.argsort(ip.t[k_sel], kind="stable")]:     # place plans on slots by start day
                    qi, d, t = ip.q[k_var], ip.d[k_var], ip.t[k_var]
                    i = unassigned[qi]
                    cand = [k for k in np.flatnonzero(slot_dev == d) if free_from[k] <= t]
                    assert cand, "aggregated plan could not be placed on slots"
                    k = max(cand, key=lambda kk: free_from[kk])                 # best fit
                    queue[k].append(i); free_from[k] = t + C[d, iss["ot"][i]]
                    assigned[i], val[i] = day, V[d, iss["ot"][i]]
                unassigned = [i for i in unassigned if np.isnan(assigned[i])]
        for k in range(len(slot_dev)):                          # work-conserving execution of committed queues
            if running[k] is None and queue[k]:
                i = queue[k].pop(0); d = slot_dev[k]
                t_serv = float(true_time(d, iss["t"][i], iss["uq"][i], sc.service))
                start[i], done[i] = day, day + t_serv
                running[k] = (i, day, day + t_serv)
        day += 1
    keep = (iss["arr"] >= sc.warmup) & (iss["arr"] < sc.warmup + sc.days)
    flow, wait = (done - iss["arr"])[keep], (start - iss["arr"])[keep]
    urg = iss["u"][keep] == 1
    out = {"issues": int(keep.sum()), "solves": solves, "overflow": overflow, "mean_value": float(np.nanmean(val[keep])),
           "median_flow": float(np.median(flow)), "mean_flow": float(flow.mean()),
           "mean_service": float((done - start)[keep].mean()), "p90_flow": float(np.percentile(flow, 90)),
           "overdue_share": float((flow > L).mean()), "mean_wait": float(wait.mean()),
           "mean_to_assign": float((assigned - iss["arr"])[keep].mean()),
           "utilization": float(np.nansum(np.clip(np.minimum(done, sc.warmup + sc.days) - np.maximum(start, sc.warmup), 0, None)) / (slots.sum() * sc.days))}
    if return_flows:                                          # validation: the individual times in the system
        out["flows"] = flow
    for name, m in (("urgent", urg), ("normal", ~urg)):
        out.update({f"{name}_mean_wait": float(wait[m].mean()), f"{name}_median_flow": float(np.median(flow[m])),
                    f"{name}_overdue_share": float((flow[m] > L).mean())})
    return out


if __name__ == "__main__":
    import time
    for cap in (1.0, 0.5):
        for labels, lam in (("none", 1.0), ("perfect", 1.0), ("perfect", 0.0)):
            sc = Scen(labels=labels, capacity=cap)
            t0 = time.time(); r = run(sc, lam, seed=1)
            print(f"cap {cap} {labels:8s} lam {lam}: {time.time() - t0:5.1f} s", {k: round(v, 3) for k, v in r.items()}, flush=True)

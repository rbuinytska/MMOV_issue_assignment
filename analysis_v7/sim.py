"""Model v7: daily discrete-event simulation of issue assignment (docs/model_v7.md).

One day = one step. Every day the planner assigns waiting issues to free slots of the 15 assignees.
The daily problem is a rectangular assignment problem (special case of the transportation LP): min(waiting,
free slots) pairs of minimum total cost. It is solved exactly by scipy linear_sum_assignment, a modified
Jonker-Volgenant algorithm (Crouse 2016); check_highs.py verifies the optimal values with the HiGHS MILP solver.

Selection when there are more waiting issues than free slots:
  "model" - the assignment model itself chooses which issues are served (as the S-DABT integer program);
  "fifo"  - first come first served (urgent issues first if the policy has an urgency weight and urgent_first).

Common random numbers: in a replication every issue has the same arrival day, true type and urgency,
observed (classifier) labels and standard-normal service shock z under every policy; its service time
with assignee d is  true_median[d, true type] * exp(sigma * z).
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
CAL = json.loads((ROOT / "results" / "v7_calibration.json").read_text())
TYPES = CAL["types"]
PEOPLE = CAL["assignees"]
ND, NT = len(PEOPLE), len(TYPES)
TRUE_MED = np.array([[CAL["true_median_days"][d][t] for t in TYPES] for d in PEOPLE])      # ND x NT
HIST_N = np.array([[CAL["history_counts"][d][t] for t in TYPES] for d in PEOPLE])
SLOTS = np.array([CAL["slots"][d] for d in PEOPLE])
SHARE = np.array([[CAL["suitability_share"][d][t] for t in TYPES] for d in PEOPLE])        # columns sum to 1
RATES = np.array([[CAL["rates_per_day"][f"{t}|{u}"] for u in ("N", "S")] for t in TYPES])  # NT x 2
OVERDUE = CAL["overdue_days_q3"]
FLOOR, K_SHRINK, B_INT, GAMMA = 0.1, 10, 200, 0.8

# confusion matrices M[true, observed] measured on CPython (training period)
TYPE_M = {"perfect": np.eye(3),
          "text": np.array([[0.923, 0.026, 0.051],      # notebook v5, section 9e (zero-shot DeBERTa)
                            [0.447, 0.453, 0.101],
                            [0.119, 0.059, 0.822]])}
URG_M = {"perfect": np.eye(2),
         "zero-shot": np.array([[1 - 0.061, 0.061], [1 - 0.23, 0.23]]),     # v6 step 5, top 7 % of scores
         "trained": np.array([[1 - 0.049, 0.049], [1 - 0.39, 0.39]])}       # v6 step 6, out-of-fold, top 7 %
TYPE_M = {k: m / m.sum(axis=1, keepdims=True) for k, m in TYPE_M.items()}       # rows rounded to 3 decimals
LABELS = {"perfect": ("perfect", "perfect"), "zero-shot": ("text", "zero-shot"), "trained": ("text", "trained")}


@dataclass
class Scenario:
    sigma: float = 2.13
    load: float = 1.0            # multiplier of the arrival rates
    labels: str = "perfect"      # perfect | zero-shot | trained
    history: float = 1.0         # multiplier of the history size the planner learns from
    capacity: float = 1.0        # multiplier of the S-DABT slot estimate (round half up, at least 1 slot)
    days: int = 730              # arrival window after warm-up
    warmup: int = 180

    def slots(self):
        return np.maximum(1, np.floor(SLOTS * self.capacity + 0.5)).astype(int)


@dataclass
class Policy:
    name: str                    # random | sdabt | robust
    alpha: float = 0.5           # S-DABT weight of suitability
    beta: float = 0.0            # risk aversion (weight of the worst case)
    w: float = 0.0               # weight of the worst case of urgent issues
    select: str = ""             # model | fifo; default: model for S-DABT (as the paper), fifo otherwise
    urgent_first: bool = True    # with w > 0 and fifo selection: urgent issues are served first
    label: str = field(default="")

    def __post_init__(self):
        if not self.select:
            self.select = "model" if self.name == "sdabt" else "fifo"
        if not self.label:
            if self.name == "random":
                self.label = "P0 random by history"
            elif self.name == "sdabt":
                self.label = f"P1 S-DABT (alpha={self.alpha})" + (", FIFO" if self.select == "fifo" else "")
            else:
                self.label = f"P2 beta={self.beta}, w={self.w}" + (", no urgent-first" if self.w > 0 and not self.urgent_first else "")


def assign(cost):
    """Daily assignment: min(rows, cols) pairs with minimum total cost (modified Jonker-Volgenant)."""
    return linear_sum_assignment(cost)


def planner_estimates(rng, sc):
    """Estimates the planner learns from a finite simulated history: shrunk medians c_hat and upper bounds U."""
    n = np.maximum(np.round(HIST_N * sc.history).astype(int), 0)
    samples = [[TRUE_MED[d, t] * np.exp(sc.sigma * rng.standard_normal(n[d, t])) for t in range(NT)] for d in range(ND)]
    def shrunk(sm):
        med = np.array([[np.median(s) if len(s) else np.nan for s in row] for row in sm])
        allv = [np.concatenate([sm[d][t] for d in range(ND)]) for t in range(NT)]
        tmed = np.array([np.median(v) for v in allv])
        lm = np.log(np.nan_to_num(np.clip(med, FLOOR, None), nan=1.0))
        lt = np.log(np.clip(tmed, FLOOR, None))
        return np.exp((n * lm + K_SHRINK * lt) / (n + K_SHRINK))
    c_hat = shrunk(samples)
    boots = []
    for _ in range(B_INT):
        res = [[s[rng.integers(0, len(s), len(s))] if len(s) else s for s in row] for row in samples]
        boots.append(shrunk(res))
    U = np.quantile(np.array(boots), (1 + GAMMA) / 2, axis=0)
    return c_hat, U


def make_issues(rng, sc):
    """Arrivals with true / observed labels and service shocks (common random numbers)."""
    T = sc.warmup + sc.days
    out = []
    for day in range(T):
        for t in range(NT):
            for u in range(2):
                for _ in range(rng.poisson(RATES[t, u] * sc.load)):
                    out.append((day, t, u))
    m_t, m_u = TYPE_M[LABELS[sc.labels][0]], URG_M[LABELS[sc.labels][1]]
    arr = np.array([o[0] for o in out]); tt = np.array([o[1] for o in out]); uu = np.array([o[2] for o in out])
    ot = np.array([rng.choice(NT, p=m_t[t]) for t in tt])
    ou = np.array([rng.choice(2, p=m_u[u]) for u in uu])
    z = rng.standard_normal(len(out))
    order = np.argsort(arr, kind="stable")
    return {k: v[order] for k, v in dict(arr=arr, t=tt, u=uu, ot=ot, ou=ou, z=z).items()}


def prepare(sc, seed):
    """Everything that is common to all policies in one replication (common random numbers)."""
    rng = np.random.default_rng(seed)
    c_hat, U = planner_estimates(rng, sc)
    return c_hat, U, make_issues(rng, sc)


def run(policy, sc, seed, prepared=None, detail=False):
    c_hat, U, iss = prepared if prepared is not None else prepare(sc, seed)
    rng_p = np.random.default_rng(seed + 10_000)          # randomness of the random policy only
    slots = sc.slots()
    n = len(iss["arr"])
    done = np.full(n, np.nan); start = np.full(n, np.nan); who = np.full(n, -1)
    busy_until = [[] for _ in range(ND)]                   # completion times of occupied slots
    waiting, nxt, day = [], 0, 0
    ratio_best = c_hat.min(axis=0)                         # per observed type
    smax = SHARE.max(axis=0)
    while nxt < n or waiting or any(busy_until):
        while nxt < n and iss["arr"][nxt] <= day:
            waiting.append(nxt); nxt += 1
        for d in range(ND):
            busy_until[d] = [x for x in busy_until[d] if x > day]
        free = [d for d in range(ND) for _ in range(slots[d] - len(busy_until[d]))]
        if waiting and free:
            q = list(waiting)                              # in order of arrival
            if policy.name == "random":
                pairs = []
                pool = list(free)
                for i in q:
                    if not pool:
                        break
                    p = np.array([SHARE[d, iss["ot"][i]] for d in pool]) + 1e-9
                    k = rng_p.choice(len(pool), p=p / p.sum())
                    pairs.append((i, pool.pop(k)))
            else:
                if policy.select == "fifo" and len(q) > len(free):
                    # first come first served; urgent (as observed) first if the policy weights urgency
                    prio = policy.name == "robust" and policy.w > 0 and policy.urgent_first
                    q.sort(key=lambda i: (-prio * iss["ou"][i], iss["arr"][i]))
                    q = q[:len(free)]
                ot = iss["ot"][q]
                if policy.name == "sdabt":
                    score = (policy.alpha * SHARE[:, ot].T / smax[ot][:, None]
                             + (1 - policy.alpha) * ratio_best[ot][:, None] / c_hat[:, ot].T)       # len(q) x ND
                    cost = -score
                else:
                    urg = iss["ou"][q][:, None]
                    cost = (1 - policy.beta) * c_hat[:, ot].T + policy.beta * U[:, ot].T + policy.w * urg * U[:, ot].T
                rows, cols = assign(cost[:, free])
                pairs = [(q[r], free[c]) for r, c in zip(rows, cols)]
            for i, d in pairs:
                t_serv = TRUE_MED[d, iss["t"][i]] * np.exp(sc.sigma * iss["z"][i])
                start[i], done[i], who[i] = day, day + t_serv, d
                busy_until[d].append(day + t_serv)
                waiting.remove(i)
        day += 1
    keep = (iss["arr"] >= sc.warmup) & (iss["arr"] < sc.warmup + sc.days)
    flow = (done - iss["arr"])[keep]
    wait = (start - iss["arr"])[keep]
    urg = iss["u"][keep] == 1
    busy = sum(min(done[i], sc.warmup + sc.days) - max(start[i], sc.warmup)
               for i in range(n) if done[i] > sc.warmup and start[i] < sc.warmup + sc.days)
    out = {"issues": int(keep.sum()), "mean_flow": float(flow.mean()), "p90_flow": float(np.percentile(flow, 90)),
           "median_flow": float(np.median(flow)), "mean_wait": float(wait.mean()),
           "waited_share": float((wait >= 1).mean()),
           "urgent_mean_wait": float(wait[urg].mean()) if urg.any() else np.nan,
           "urgent_mean_flow": float(flow[urg].mean()) if urg.any() else np.nan,
           "urgent_median_flow": float(np.median(flow[urg])) if urg.any() else np.nan,
           "urgent_overdue_share": float((flow[urg] > OVERDUE).mean()) if urg.any() else np.nan,
           "overdue_share": float((flow > OVERDUE).mean()), "utilization": float(busy / (slots.sum() * sc.days))}
    if detail:
        return out, {"arr": iss["arr"][keep], "wait": wait, "flow": flow, "urgent": urg}
    return out


if __name__ == "__main__":
    import time
    sc = Scenario(load=float(__import__("sys").argv[1]) if len(__import__("sys").argv) > 1 else 1.0)
    for pol in [Policy("random"), Policy("sdabt"), Policy("robust"), Policy("robust", beta=1.0), Policy("robust", beta=0.5, w=2.0)]:
        t0 = time.time(); r = run(pol, sc, seed=1)
        print(f"{pol.label:28s} {time.time() - t0:5.1f}s ", {k: round(v, 2) for k, v in r.items()})

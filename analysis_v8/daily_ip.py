"""Model v8: daily integer program of S-DABT with text-derived urgency (docs/model_v8.md).

Variables x[q, d, t] = 1 if waiting issue q starts with assignee d on day t (0 = today), defined for t + c[q, d] <= L.
  f1 = sum v[q, d] x            -> max   (S-DABT objective 2a)
  f2 = sum_{q urgent} [sum t x + L (1 - sum x)]  -> min   (start delay of urgent issues)
  sum_{d,t} x[q, d, t] <= 1                         (2b)
  active issues of d on day t <= a[d, t]            (2c + 2e, aggregated over the identical slots of d)
Daily epsilon-constraint (payoff table, Mavrotas 2009): eps = f2* + lam (f2max - f2*) or, in absolute units,
eps = min(f2max, f2* + E |S|) (E extra days of start delay allowed per urgent issue), then
  max f1 - DELTA sum t x  s.t. f2 <= eps.
Solver: HiGHS through scipy.optimize.milp.

python analysis_v8/daily_ip.py  runs the self-check: aggregated vs slot-level formulation on random small instances.
"""
import numpy as np
import scipy.sparse as sp
from scipy.optimize import Bounds, LinearConstraint, milp

DELTA = 1e-5
OPT = {"mip_rel_gap": 1e-9, "time_limit": 60.0}   # the limit is hit only in rare degenerate days


class DayIP:
    def __init__(self, c, v, a, urgent, L):
        """c, v: (nq, nd) integer days and S-DABT values; a: (nd, L) free slots; urgent: (nq,) bool."""
        nq, nd = c.shape
        nstart = np.maximum(L - c + 1, 0).ravel()                 # feasible start days per (q, d), (2d)
        qd = np.repeat(np.arange(nq * nd), nstart)
        self.q, self.d = qd // nd, qd % nd
        self.t = np.arange(len(qd)) - np.repeat(np.cumsum(nstart) - nstart, nstart)
        n = len(self.q)
        self.n, self.L = n, L
        self.v = v[self.q, self.d]
        self.g = np.where(urgent[self.q], self.t - L, 0.0)          # f2 = const + g x
        self.f2_const = L * urgent.sum()
        self.has_urgent = bool(urgent.any())
        self.urgent_n = int(urgent.sum())
        rows_q = sp.csr_matrix((np.ones(n), (self.q, np.arange(n))), shape=(nq, n))
        dur = c[self.q, self.d]
        cidx = np.repeat(np.arange(n), dur)
        off = np.arange(len(cidx)) - np.repeat(np.cumsum(dur) - dur, dur)
        r = self.d[cidx] * L + self.t[cidx] + off                  # days t .. t + c - 1 occupied
        rows_cap = sp.csr_matrix((np.ones(len(r)), (r, cidx)), shape=(nd * L, n))
        self.base = [LinearConstraint(rows_q, 0, 1), LinearConstraint(rows_cap, 0, a.ravel())]

    def _solve(self, obj, extra=()):
        res = milp(obj, constraints=self.base + list(extra), integrality=np.ones(self.n), bounds=Bounds(0, 1), options=OPT)
        if res.status == 1 and res.x is not None:          # time limit: keep the best incumbent
            import sys
            print("WARNING time limit hit, incumbent used", file=sys.stderr, flush=True)
        else:
            assert res.status == 0, res.message
        return np.round(res.x)

    def f1(self, x):
        return float((self.v * x).sum())

    def f2(self, x):
        return float(self.f2_const + (self.g * x).sum())

    def payoff(self):
        x1 = self._solve(-self.v)
        f1s = self.f1(x1)
        x1 = self._solve(self.g, [LinearConstraint(self.v[None, :], f1s - 1e-7 * max(1, abs(f1s)), np.inf)])
        x2 = self._solve(self.g)
        f2s = self.f2(x2)
        x2 = self._solve(-self.v, [LinearConstraint(self.g[None, :], -np.inf, f2s - self.f2_const + 1e-7)])
        return {"f1*": f1s, "f2 at f1*": self.f2(x1), "f2*": f2s, "f1 at f2*": self.f1(x2)}

    def solve(self, lam=1.0, use_urgency=True, eps_days=None):
        """Returns the plan x and the payoff table (None when the urgency criterion is not active)."""
        obj = -self.v + DELTA * self.t
        if self.n == 0:
            return np.zeros(0), None
        if not (use_urgency and self.has_urgent):
            return self._solve(obj), None
        pt = self.payoff()
        if eps_days is None:                                     # relative level in the daily payoff range
            eps = pt["f2*"] + lam * (pt["f2 at f1*"] - pt["f2*"])
        else:                                                    # absolute: E extra days per urgent issue
            eps = min(pt["f2 at f1*"], pt["f2*"] + eps_days * self.urgent_n)
        x = self._solve(obj, [LinearConstraint(self.g[None, :], -np.inf, eps - self.f2_const + 1e-7)])
        return x, pt

    def starts_today(self, x):
        k = np.flatnonzero((x > 0.5) & (self.t == 0))
        return list(zip(self.q[k], self.d[k]))


def slot_level_value(c, v, busy_from, urgent, L, lam, eps=None, obj="f1"):
    """Reference formulation with explicit slots (as S-DABT 2c, 2e): slot j of assignee d is free from day busy_from[d][j]."""
    nq, nd = c.shape
    idx = [(qi, di, j, ti) for qi in range(nq) for di in range(nd) for j in range(len(busy_from[di]))
           for ti in range(busy_from[di][j], L - c[qi, di] + 1)]
    n = len(idx)
    if n == 0:
        return 0.0, float(L * urgent.sum())
    A_q = np.zeros((nq, n))
    keys = [(di, j, tt) for di in range(nd) for j in range(len(busy_from[di])) for tt in range(L)]
    pos = {k: i for i, k in enumerate(keys)}
    A_s = np.zeros((len(keys), n))
    vv, gg = np.zeros(n), np.zeros(n)
    for k, (qi, di, j, ti) in enumerate(idx):
        A_q[qi, k] = 1
        for tt in range(ti, ti + c[qi, di]):
            A_s[pos[(di, j, tt)], k] = 1
        vv[k] = v[qi, di]; gg[k] = (ti - L) if urgent[qi] else 0
    cons = [LinearConstraint(A_q, 0, 1), LinearConstraint(A_s, 0, 1)]
    if eps is not None:
        cons.append(LinearConstraint(gg[None, :], -np.inf, eps - L * urgent.sum() + 1e-7))
    o = -vv if obj == "f1" else gg
    res = milp(o, constraints=cons, integrality=np.ones(n), bounds=Bounds(0, 1), options=OPT)
    x = np.round(res.x)
    return float(vv @ x), float(L * urgent.sum() + gg @ x)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    worst = 0.0
    for it in range(60):
        nq, nd, L = rng.integers(2, 9), rng.integers(1, 4), int(rng.integers(5, 12))
        c = rng.integers(1, L, (nq, nd))
        v = rng.uniform(0.1, 1, (nq, nd))
        urgent = rng.random(nq) < 0.4
        busy_from = [sorted(rng.integers(0, L, rng.integers(1, 4)).tolist()) for _ in range(nd)]
        a = np.array([[sum(b <= tt for b in busy_from[di]) for tt in range(L)] for di in range(nd)])
        ip = DayIP(c, v, a, urgent, L)
        if ip.n == 0:
            continue
        f1_agg = ip.f1(ip._solve(-ip.v))
        f1_slot, _ = slot_level_value(c, v, busy_from, urgent, L, 1.0)
        diffs = [abs(f1_agg - f1_slot)]
        if urgent.any():
            pt = ip.payoff()
            _, f2_slot = slot_level_value(c, v, busy_from, urgent, L, 1.0, obj="f2")
            diffs.append(abs(pt["f2*"] - f2_slot))
            for lam in (0.0, 0.5):
                eps = pt["f2*"] + lam * (pt["f2 at f1*"] - pt["f2*"])
                x = ip._solve(-ip.v, [LinearConstraint(ip.g[None, :], -np.inf, eps - ip.f2_const + 1e-7)])
                f1s, _ = slot_level_value(c, v, busy_from, urgent, L, lam, eps=eps)
                diffs.append(abs(ip.f1(x) - f1s))
        worst = max(worst, max(diffs))
    print(f"60 random instances: max |aggregated - slot-level| optimal value = {worst:.2e}")

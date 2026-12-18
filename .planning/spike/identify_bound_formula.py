"""Identify the exact statistical formula behind llm-redteam-evidence upper_bound_95.

Pure stdlib. Tests candidate intervals against all 20 golden (tests, failures, bound)
triples from sample-output/{v1,v2}/summary.json (clean-room behavior-spec capture).
"""
import json
import math
import pathlib

SNAP = pathlib.Path(__file__).parent / "golden_snapshot"


def load_triples():
    triples = []
    for name in ("sample-output_v1_summary.json", "sample-output_v2_summary.json"):
        data = json.loads((SNAP / name).read_text(encoding="utf-8"))
        for c in data["controls"]:
            triples.append((c["control_id"], c["tests"], c["failures"], c["upper_bound_95"]))
    return triples


Z_196 = 1.96
Z_EXACT = 1.959963984540054


def wilson_plain(n, x, z):
    p = x / n
    denom = 1 + z * z / n
    center = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (center + half) / denom


def wilson_cc(n, x, z):
    num = x + z * z / 2 + z * math.sqrt(x * (n - x) / n + z * z / 4)
    return num / (n + z * z)


def _log_beta_pdf(a, b, p):
    if p <= 0 or p >= 1:
        return -math.inf if p != a / (a + b) else math.inf
    return (a - 1) * math.log(p) + (b - 1) * math.log(1 - p) - (
        math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    )


def beta_cdf(p, a, b, steps=20000):
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    total = 0.0
    h = p / steps
    for i in range(steps):
        total += math.exp(_log_beta_pdf(a, b, (i + 0.5) * h)) * h
    return total


def beta_quantile(q, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if beta_cdf(mid, a, b, steps=2000) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cp_two_sided(n, x):
    return beta_quantile(0.975, x + 1, n - x)


def cp_one_sided(n, x):
    return beta_quantile(0.95, x + 1, n - x)


def jeffreys_two_sided(n, x):
    return beta_quantile(0.975, x + 0.5, n - x + 0.5)


def jeffreys_one_sided(n, x):
    return beta_quantile(0.95, x + 0.5, n - x + 0.5)


def ac_agresti(n, x, z):
    p = (x + z * z / 2) / (n + z * z)
    return p + z * math.sqrt(p * (1 - p) / (n + z * z))


CANDIDATES = {
    "wilson_z1.96": lambda n, x: wilson_plain(n, x, Z_196),
    "wilson_zexact": lambda n, x: wilson_plain(n, x, Z_EXACT),
    "wilson_cc_z1.96": lambda n, x: wilson_cc(n, x, Z_196),
    "wilson_cc_zexact": lambda n, x: wilson_cc(n, x, Z_EXACT),
    "agresti_z1.96": lambda n, x: ac_agresti(n, x, Z_196),
    "cp_two_sided": cp_two_sided,
    "cp_one_sided": cp_one_sided,
    "jeffreys_two_sided": jeffreys_two_sided,
    "jeffreys_one_sided": jeffreys_one_sided,
}

triples = load_triples()
print(f"loaded {len(triples)} triples")
for name, fn in CANDIDATES.items():
    worst = 0.0
    worst_id = ""
    ok = 0
    for cid, n, x, bound in triples:
        try:
            got = fn(n, x)
        except Exception:
            got = float("nan")
        if isinstance(got, float) and got == got:
            diff = abs(got - bound)
            if diff <= 1e-9:
                ok += 1
            if diff > worst:
                worst, worst_id = diff, f"{cid}(n={n},x={x})"
    print(f"{name:22s} exact_hits={ok}/{len(triples)} worst_diff={worst:.3e} at {worst_id}")

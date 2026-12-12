"""Minimize weighted certificate exposure with exact assignment per owner."""

from collections import defaultdict
from datetime import timedelta

from studio import sample, instant


def demo():
    rows = sample()
    services = sorted({r["service"] for r in rows})
    return dict(rows=rows, weekly_capacity=2, completion_days=3,
                weights={s: (10 if i % 9 == 0 else 1) for i, s in enumerate(services)})


def assignment(cost):
    """Hungarian algorithm. Dual prices certify the minimum assignment cost."""
    n = len(cost)
    if any(len(row) != n for row in cost):
        raise ValueError("expected square cost matrix")
    u, v, matching, previous = [[0]*(n+1) for _ in range(4)]
    for i in range(1, n+1):
        matching[0] = i
        j = 0
        slack, visited = [float("inf")]*(n+1), set()
        while matching[j]:
            visited.add(j)
            row = matching[j]
            step = float("inf")
            for k in range(1, n+1):
                if k in visited:
                    continue
                reduced = cost[row-1][k-1]-u[row]-v[k]
                if reduced < slack[k]:
                    slack[k], previous[k] = reduced, j
                if slack[k] < step:
                    step, target = slack[k], k
            for k in range(n+1):
                if k in visited:
                    u[matching[k]] += step
                    v[k] -= step
                else:
                    slack[k] -= step
            j = target
        while j:
            matching[j] = matching[previous[j]]
            j = previous[j]
    slot = [0]*n
    for j in range(1, n+1):
        slot[matching[j]-1] = j-1
    return slot, sum(u[1:])+sum(v[1:])


def evaluate(data, now):
    capacity, duration = data["weekly_capacity"], data["completion_days"]
    weights = data["weights"]
    if any(type(x) is not int or x <= 0 for x in [capacity, duration, *weights.values()]):
        raise ValueError("positive integer weights, capacity and duration required")
    groups = defaultdict(dict)
    for r in data["rows"]:
        ticket = groups[r["owner"]].setdefault(r["certificate"],
                 dict(expiry=instant(r["expires"]), lead=0, weight=0))
        ticket["lead"] = max(ticket["lead"], int(r["lead_days"]))
        ticket["weight"] += weights[r["service"]]
    evidence, bounds = [], {}
    baseline = optimal = 0
    for owner, tickets in sorted(groups.items()):
        keys = sorted(tickets, key=lambda k: (tickets[k]["expiry"]-
                      timedelta(days=tickets[k]["lead"]), tickets[k]["expiry"], k))
        completion = [now+timedelta(days=duration+7*(j//capacity)) for j in range(len(keys))]
        def loss(t, when):
            late = when-max(now, t["expiry"])
            return t["weight"]*max(0, late.days*86400+late.seconds+bool(late.microseconds))
        cost = [[loss(tickets[k], finish) for finish in completion] for k in keys]
        slots, bound = assignment(cost)
        bounds[owner] = bound
        for i, key in enumerate(keys):
            j = slots[i]
            baseline += cost[i][i]
            optimal += cost[i][j]
            evidence.append(dict(certificate=key, owner=owner, weight=tickets[key]["weight"],
                                 expires=tickets[key]["expiry"].isoformat(),
                                 baseline_finish=completion[i].isoformat(),
                                 optimized_finish=completion[j].isoformat(),
                                 saved_weighted_seconds=cost[i][i]-cost[i][j]))
    if sum(bounds.values()) != optimal:
        raise ArithmeticError("assignment failed dual bound check")
    return dict(metrics={"Baseline wt. days": round(baseline/86400, 2),
                         "Optimal wt. days": round(optimal/86400, 2),
                         "Improvement %": round(100*(baseline-optimal)/baseline, 2) if baseline else 0,
                         "Worse tickets": sum(x["saved_weighted_seconds"] < 0 for x in evidence)},
                dual_bounds_seconds=bounds, evidence=evidence)

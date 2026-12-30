"""Synthetic replay. No operational data."""
from itertools import combinations
from datetime import datetime, timedelta, timezone
import json
from engine import group, CUT


def replay(services, shift=False):
    rows, gold = [], []
    origin = datetime(2026,1,1,tzinfo=timezone.utc)
    for service in services:
        for minute, region, code in [(0,"Karachi",502),(0,"Lahore",503),(20,"Karachi",504)]:
            for n, messages in enumerate([
                ["db pool exhausted", "database pool full", "db pool saturated", "connection pool exhausted"],
                ["cache down","cache unavailable","cache down","cache unreachable"],
                ["cache replica down","cache replica unreachable","replica cache offline"],
                [f"gateway {code} failure",f"gateway {code} failed",f"gateway {code} failure"],
                ["gateway 500 failure","gateway 500 failed"],
                ["request latency 500ms","request latency 800ms","slow request"],
                ["database pool full","db pool exhausted"]]):
                for j,msg in enumerate(messages):
                    if shift and j == 1:
                        msg = ["primary database pool full", "cache unavailable", "cache replica down",
                               f"gateway {code} failed upstream", "gateway 500 failure",
                               "request latency 425ms", "db pool full"][n]
                    if n == 0:
                        msg += f" pod=node-{j}"
                    rows.append(dict(id=str(len(rows)), service=service, environment="prod",
                                     time=(origin+timedelta(minutes=minute,seconds=j*30+n)).isoformat(),
                                     message=msg, region=region, state="resolved" if n==6 else "firing",
                                     severity="critical" if j==1 else "warning"))
                    gold.append((service,region,minute,n))
    return sorted(rows,key=lambda r:r["time"]),gold


def score(data, cutoff=CUT, exact=False):
    rows, gold = data
    truth = {(a,b) for a,b in combinations(range(len(rows)),2) if gold[a]==gold[b]}
    clusters = group(rows,cutoff,exact)
    found = {tuple(sorted((int(a["id"]),int(b["id"])))) for cluster in clusters
             for a,b in combinations(cluster["events"],2)}
    tp = len(found & truth)
    return dict(events=len(rows), groups=len(clusters), correct=tp, false_links=len(found-truth),
                missed=len(truth-found), f1=round(2*tp/(len(found)+len(truth)),4))


if __name__ == "__main__":
    dev = replay(["Cart","API"])
    sweep = {c:score(dev,c) for c in [.35,.45,.55,.65,.75,.85]}
    chosen = max(sweep,key=lambda c:(sweep[c]["f1"],c))
    test = replay(["Ledger","Payroll","Shipping","Stock"], shift=True)
    print(json.dumps(dict(development=sweep,chosen=chosen,exact=score(test,exact=True),
                          correlation=score(test,chosen)),indent=2))

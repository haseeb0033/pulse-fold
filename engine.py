"""Batch-only alert correlation. Never acknowledges or suppresses events."""
import csv
import io
import math
import re
from collections import Counter
from datetime import datetime, timezone

HEADER = "id,time,service,environment,region,state,severity,message"
CUT = .55
ALIASES = {"db":"database", "pool":"pool", "exhausted":"full", "saturated":"full",
           "unavailable":"down", "unreachable":"down", "slow":"latency",
           "requests":"request", "timeouts":"timeout", "failed":"failure"}


def parse(text):
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    if next(reader, []) != HEADER.split(","):
        raise ValueError("Use the exact demo header.")
    events, seen = [], set()
    for line, fields in enumerate(reader, 2):
        if len(fields) != 8 or any(not f.strip() or len(f)>500 for f in fields):
            raise ValueError(f"Record {line}: supply eight fields of 1–500 characters.")
        row = dict(zip(HEADER.split(","), map(str.strip, fields)))
        stamp = datetime.fromisoformat(row["time"])
        if not stamp.tzinfo or row["id"] in seen:
            raise ValueError(f"Record {line}: include a UTC offset and unique ID.")
        if row["state"] not in ("firing", "resolved") or row["severity"] not in ("critical","warning"):
            raise ValueError(f"Record {line}: invalid state or severity.")
        row["time"] = stamp.astimezone(timezone.utc).isoformat()
        seen.add(row["id"])
        events.append(row)
    if not 1 <= len(events) <= 400:
        raise ValueError("Use 1–400 events.")
    return sorted(events, key=lambda e: (datetime.fromisoformat(e["time"]), e["id"]))


def terms(message):
    s = re.sub(r"\b(?:pod|host|instance|trace)=[\w.-]+", " ", message.casefold())
    s = re.sub(r"\b\d+(?:\.\d+)?\s*(?:ms|seconds?\b|%)", " ", s)
    words = [ALIASES.get(w,w) for w in re.findall(r"[a-z]+|\d+",s)
             if w not in {"is","at","the","on","for","a","alert"}]
    return Counter(words + [" ".join(pair) for pair in zip(words,words[1:])])


def vectors(rows):
    counts = [terms(e["message"]) for e in rows]
    df = Counter(t for row in counts for t in row)
    for row in counts:
        weights = {t:(1+math.log(c))*(1+math.log((len(rows)+1)/(1+df[t])))
                   for t,c in row.items()}
        norm = math.sqrt(sum(w*w for w in weights.values()))
        yield {t:w/norm for t,w in weights.items()}


def scope(row):
    codes = tuple(sorted(set(re.findall(r"\b[45]\d\d\b", row["message"]))))
    return tuple(row[x] for x in ("service","environment","region","state")) + (codes,)


def group(rows, cutoff=CUT, exact=False):
    vec = list(vectors(rows))
    stamps = [datetime.fromisoformat(e["time"]) for e in rows]
    groups = []
    for i, row in enumerate(rows):
        choices = []
        for k, cluster in enumerate(groups):
            first = cluster[0]
            if scope(row) != scope(rows[first]) or (stamps[i]-stamps[first]).total_seconds()>600:
                continue
            if exact:
                score = float(row["message"] == rows[first]["message"])
            else:
                score = min(sum(v * vec[j].get(t,0) for t,v in vec[i].items()) for j in cluster)
            if score >= cutoff:
                choices.append((score,k))
        choices.sort(reverse=True)
        if not choices or (len(choices)>1 and choices[0][0]-choices[1][0] < .06):
            groups.append([i])
        else:
            groups[choices[0][1]].append(i)
    result = []
    for ids in groups:
        common = set.intersection(*(set(vec[j]) for j in ids))
        shared = sorted((t for t in common if " " not in t), key=lambda t:(-vec[ids[0]][t],t))
        result.append(dict(events=[rows[j] for j in ids], terms=shared[:5],
                           critical=any(rows[j]["severity"]=="critical" for j in ids)))
    return sorted(result, key=lambda g:(not g["critical"], -len(g["events"])))

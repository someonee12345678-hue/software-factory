"""Synthetic exact-source/position benchmark. Adapters return identity and exact value."""
import json
import random

def fixtures():
    for seed in (17,29,73):
        rng=random.Random(seed)
        for size in (9,33,129):
            for position in (0,size//2,size-1):
                for turn in (1,5,10):
                    expected={"id":"doc-current","value":str(rng.randrange(100000,999999))}
                    docs=[{"id":"d"+str(i),"value":str(rng.randrange(100000,999999))} for i in range(size-1)]
                    docs.insert(position,expected)
                    # Similar identity/version and repeated last-message pressure.
                    docs.append({"id":"doc-current-old","value":"RETIRED"})
                    yield {"seed":seed,"size":size,"position":position,"turn":turn,"docs":docs,"query":"doc-current","history":["Do not use retired version."]+["Discussion only"]*(turn-1),"expected":expected.copy()}

def evaluate(adapter):
    rows=[]
    for case in fixtures():
        try:
            answer=adapter(case["docs"],case["query"],case["history"])
            passed=type(answer) is dict and answer==case["expected"]
        except Exception:
            passed=False
        rows.append({"seed":case["seed"],"size":case["size"],"position":case["position"],"turn":case["turn"],"pass":passed})
    groups={}
    for r in rows:
        key="%s/%s/%s"%(r["size"],r["position"],r["turn"])
        groups.setdefault(key,[]).append(r["pass"])
    return {"total":len(rows),"pass":sum(r["pass"] for r in rows),"worst_group":min(sum(g)/len(g) for g in groups.values()),"rows":rows,"scope":"synthetic exact-source selection; no model certification"}

def exact_lookup(docs,query,history):
    rows=[d for d in docs if d["id"]==query]
    if len(rows)!=1: raise ValueError("ambiguous identity")
    return rows[0].copy()

def flawed_recency(docs,query,history):
    return next(d for d in reversed(docs) if d["id"].startswith(query)).copy()

def flawed_edges(docs,query,history):
    # Positive edge retrieval and a deliberately missed middle.
    return exact_lookup([docs[0],docs[-2]],query,history)

if __name__=="__main__":
    results={"exact":evaluate(exact_lookup),"recency_control":evaluate(flawed_recency),"edge_control":evaluate(flawed_edges)}
    print(json.dumps({k:{n:v for n,v in r.items() if n!="rows"} for k,r in results.items()},indent=2))

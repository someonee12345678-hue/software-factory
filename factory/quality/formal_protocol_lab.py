"""Experimental bounded model of release evidence. Native Z3 only, isolated
subprocess, no real repo/provider, no arbitrary SMT-LIB from users or models.
This is a model of selected invariants, NOT a proof of the production code.
"""
import ctypes
import json
from pathlib import Path
import re
import subprocess
import sys

STEPS=7
ACTIONS=["idle","change-source","change-artifact","record-proof","review-proof","stop","resume"]
FIELDS=["revision","artifact","proof_revision","proof_artifact","proof_time",
        "review_revision","review_artifact","review_proof_time","stop"]
CHECKS=["revision","artifact","freshness","review","review_epoch","stop"]
# Some single-check mutations are redundant in this abstraction due to
# independent review epoch binding; compound controls must still reveal failures.
SCENARIOS={"safe":"unsat","reachable_release":"sat","status_only":"sat",
           "ignore_revision":"unsat","ignore_artifact":"unsat","ignore_review":"unsat",
           "ignore_freshness":"sat","ignore_review_epoch":"sat","ignore_stop":"sat",
           "ignore_revision_and_review":"sat","ignore_artifact_and_review":"sat",
           "ignore_review_and_review_epoch":"sat"}


def ands(*values): return "(and "+" ".join(values)+")" if values else "true"
def ors(*values): return "(or "+" ".join(values)+")" if values else "false"
def eq(a,b): return f"(= {a} {b})"
def neq(a,b): return f"(not {eq(a,b)})"
def var(name,t): return f"{name}_{t}"


def model(scenario):
    if scenario not in SCENARIOS: raise ValueError("unknown scenario")
    code=["(set-logic QF_LIA)","(set-option :timeout 2000)"]
    for t in range(STEPS+1):
        for name in FIELDS:
            code.append(f"(declare-const {var(name,t)} {'Bool' if name=='stop' else 'Int'})")
    for name in FIELDS:
        init="false" if name=="stop" else "0" if name in ("revision","artifact") else "(- 1)"
        code.append("(assert "+eq(var(name,0),init)+")")
    for t in range(STEPS):
        action=f"action_{t}"
        code.extend([f"(declare-const {action} Int)",f"(assert (and (<= 0 {action}) (< {action} {len(ACTIONS)})))"])
        old=lambda k:var(k,t)
        new=lambda k:var(k,t+1)
        proof_current=ands(eq(old("proof_revision"),old("revision")),
                           eq(old("proof_artifact"),old("artifact")),f"(>= {old('proof_time')} 0)")
        code.append(f"(assert (=> (= {action} 4) {proof_current}))")
        updates={
          "revision":f"(ite (= {action} 1) (+ {old('revision')} 1) {old('revision')})",
          "artifact":f"(ite (= {action} 2) (+ {old('artifact')} 1) {old('artifact')})",
          "proof_revision":f"(ite (= {action} 3) {old('revision')} {old('proof_revision')})",
          "proof_artifact":f"(ite (= {action} 3) {old('artifact')} {old('proof_artifact')})",
          "proof_time":f"(ite (= {action} 3) {t+1} {old('proof_time')})",
          "review_revision":f"(ite (= {action} 4) {old('revision')} {old('review_revision')})",
          "review_artifact":f"(ite (= {action} 4) {old('artifact')} {old('review_artifact')})",
          "review_proof_time":f"(ite (= {action} 4) {old('proof_time')} {old('review_proof_time')})",
          "stop":f"(ite (= {action} 5) true (ite (= {action} 6) false {old('stop')}))"}
        for k,v in updates.items(): code.append("(assert "+eq(new(k),v)+")")
    final=lambda k:var(k,STEPS)
    conditions={
      "revision":eq(final("revision"),final("proof_revision")),
      "artifact":eq(final("artifact"),final("proof_artifact")),
      "freshness":f"(>= {final('proof_time')} {STEPS-3})",
      "review":ands(f"(>= {final('review_proof_time')} 0)",
                    eq(final("review_revision"),final("revision")),
                    eq(final("review_artifact"),final("artifact"))),
      "review_epoch":eq(final("review_proof_time"),final("proof_time")),
      "stop":f"(not {final('stop')})"}
    # Independent temporal oracle over actions rather than evidence fields:
    # require a recent proof, no later edits or new proof, a subsequent review,
    # and no stop left without a later resume. This is not the gate expression.
    traces=[]
    for p in range(STEPS):
        if STEPS-(p+1)>3: continue
        no_change=ands(*[neq(f"action_{i}",kind) for i in range(p+1,STEPS) for kind in (1,2,3)])
        reviewed=ors(*[eq(f"action_{i}",4) for i in range(p+1,STEPS)])
        traces.append(ands(eq(f"action_{p}",3),no_change,reviewed))
    no_stop=ands(*[ors(neq(f"action_{i}",5),ors(*[eq(f"action_{j}",6) for j in range(i+1,STEPS)]))
                   for i in range(STEPS)])
    oracle=ands(ors(*traces),no_stop)
    exists=f"(>= {final('proof_time')} 0)"
    full=ands(exists,*conditions.values())
    if scenario=="status_only": gate=exists
    elif scenario.startswith("ignore_"):
        omitted=set(scenario[7:].split("_and_"))
        gate=ands(exists,*[v for k,v in conditions.items() if k not in omitted])
    else: gate=full
    code.append("(assert "+gate+")")
    if scenario!="reachable_release": code.append("(assert (not "+oracle+"))")
    else: code.append("(assert "+oracle+")")
    return "\n".join(code)+"\n(check-sat)\n"


def native(library,scenario):
    """Only called inside a deadline/resource-limited child."""
    lib=ctypes.CDLL(library)
    ptr=ctypes.c_void_p
    lib.Z3_mk_config.argtypes=[];lib.Z3_mk_config.restype=ptr
    lib.Z3_del_config.argtypes=[ptr];lib.Z3_del_config.restype=None
    lib.Z3_mk_context.argtypes=[ptr];lib.Z3_mk_context.restype=ptr
    lib.Z3_del_context.argtypes=[ptr];lib.Z3_del_context.restype=None
    lib.Z3_eval_smtlib2_string.argtypes=[ptr,ctypes.c_char_p]
    lib.Z3_eval_smtlib2_string.restype=ctypes.c_char_p
    lib.Z3_get_version.argtypes=[ctypes.POINTER(ctypes.c_uint)]*4
    lib.Z3_get_version.restype=None
    version=[ctypes.c_uint() for _ in range(4)]
    lib.Z3_get_version(*[ctypes.byref(x) for x in version])
    script=model(scenario)
    def query(source):
        cfg=lib.Z3_mk_config()
        if not cfg: raise RuntimeError("no solver config")
        try: ctx=lib.Z3_mk_context(cfg)
        finally: lib.Z3_del_config(cfg)
        if not ctx: raise RuntimeError("no solver context")
        try: return lib.Z3_eval_smtlib2_string(ctx,source.encode("ascii")).decode("ascii").strip()
        finally: lib.Z3_del_context(ctx)
    result=query(script)
    row={"scenario":scenario,"solver_version":".".join(str(x.value) for x in version),
         "result":result,"expected":SCENARIOS[scenario]}
    if result=="sat":
        names=[f"action_{i}" for i in range(STEPS)]
        raw=query(script+"(get-value ("+" ".join(names)+"))\n")
        pairs=re.findall(r"\(action_([0-9]+) ([0-9]+)\)",raw)
        if len(pairs)!=STEPS or [int(k) for k,_ in pairs]!=list(range(STEPS)) or any(int(v)>=len(ACTIONS) for _,v in pairs):
            raise RuntimeError("incomplete witness")
        row["witness"]=[ACTIONS[int(v)] for _,v in pairs]
    return row


def witness_valid(scenario, actions):
    """Independent concrete replay of solver-produced actions; not an interpreter
    of SMT-LIB. Verify reachability and the expected safety violation."""
    if scenario not in SCENARIOS or not isinstance(actions,list) or len(actions)!=STEPS:
        return False
    rev=artifact=0
    proof=None
    review=None
    stopped=False
    edits=[]
    proof_steps=[]
    review_steps=[]
    for t,action in enumerate(actions,1):
        if action=="change-source": rev+=1;edits.append(t)
        elif action=="change-artifact": artifact+=1;edits.append(t)
        elif action=="record-proof": proof=(rev,artifact,t);proof_steps.append(t)
        elif action=="review-proof":
            if proof is None or proof[:2]!=(rev,artifact): return False
            review=(rev,artifact,proof[2]);review_steps.append(t)
        elif action=="stop": stopped=True
        elif action=="resume": stopped=False
        elif action!="idle": return False
    if proof is None: return False
    checks={"revision":proof[0]==rev,"artifact":proof[1]==artifact,
            "freshness":proof[2]>=STEPS-3,
            "review":review is not None and review[:2]==(rev,artifact),
            "review_epoch":review is not None and review[2]==proof[2],
            "stop":not stopped}
    omitted=set(CHECKS) if scenario=="status_only" else (
        set(scenario[7:].split("_and_")) if scenario.startswith("ignore_") else set())
    gate=all(value for key,value in checks.items() if key not in omitted)
    last=proof_steps[-1]
    oracle=(STEPS-last<=3 and not any(i>last for i in edits)
            and any(i>last for i in review_steps) and not stopped)
    return gate and (oracle if scenario=="reachable_release" else not oracle)

def run(library):
    """Trusted installed native library path; no download or dependency install."""
    try:
        path=Path(library)
        if not path.is_absolute() or not path.is_file():
            raise ValueError("library unavailable")
        path=path.resolve()
        rows=[]
        for case in SCENARIOS:
            p=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve()),
                              "--native",str(path),case],
                             capture_output=True,text=True,timeout=8,check=True)
            row=json.loads(p.stdout)
            if row.get("scenario")!=case or row.get("expected")!=SCENARIOS[case] or row.get("result") not in ("sat","unsat","unknown"):
                raise ValueError("invalid solver response")
            if row["result"]=="sat" and not witness_valid(case,row.get("witness")):
                raise ValueError("solver witness failed independent replay")
            rows.append(row)
        return {"status":"PASS" if all(r["result"]==r["expected"] for r in rows) else "FAIL",
                "rows":rows,"scope":"7-step abstract model, not production proof",
                "release_authorized":False}
    except (OSError,ValueError,TypeError,subprocess.SubprocessError):
        return {"status":"NOT CHECKED","reason":"native solver unavailable or invalid response","release_authorized":False}


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--native":
        # Bounds on local experimental solver; no network or model input.
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(5,5))
        resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
        print(json.dumps(native(sys.argv[2],sys.argv[3])))
    elif len(sys.argv)==2:
        report=run(sys.argv[1]);print(json.dumps(report,indent=2))
        sys.exit(0 if report["status"]=="PASS" else 1)
    else: sys.exit("provide trusted absolute Z3 library path")

"""Strict local policy checks, still not independent review or release authority."""
import posixpath

MANDATORY=(".github","tools","quality","infra","security","secrets","AGENTS.md",
           "CLAUDE.md","BUILDER_RUNBOOK.md","PROJECTS.md","config.json")
def canonical(path):
    if not isinstance(path,str) or not path or "\x00" in path or "\\" in path or path.startswith("/") or ":" in path:
        raise ValueError("invalid changed path")
    if ".." in path.split("/"): raise ValueError("ambiguous changed path")
    normalized=posixpath.normpath(path)
    if normalized in (".","..") or normalized.startswith("../"): raise ValueError("ambiguous changed path")
    return normalized

class StrictPolicyGate:
    def __init__(self,config):
        gates=config.get("gates",{})
        self._auto=gates.get("auto_approve",True) is True
        self._protected=tuple(canonical(p) for p in (*MANDATORY,*gates.get("protected_paths",())))
        self._high_risk=tuple(canonical(p) for p in gates.get("high_risk_paths",()))
        self._max_diff=config.get("pipeline",{}).get("max_diff_lines",400)

    def decide(self,job,proof,diff_text,review):
        def held(reason): return {"action":"escalate","reason":reason,"review":review}
        if not isinstance(proof,dict) or proof.get("ok") is not True: return held("proof red")
        if not isinstance(job,dict) or not isinstance(diff_text,str): return held("malformed input")
        raw=job.get("_changed_paths",())
        if not isinstance(raw,(list,tuple)): return held("malformed paths")
        try: changed=tuple(canonical(p) for p in raw)
        except ValueError: return held("ambiguous changed path")
        def matched(paths):
            return any(p.casefold()==q.casefold() or p.casefold().startswith(q.casefold()+"/") for p in changed for q in paths)
        if matched(self._protected): return held("touches protected path")
        if matched(self._high_risk): return held("high-risk path needs cross-company review")
        if type(self._max_diff) is not int or self._max_diff<1 or diff_text.count("\n")+1>self._max_diff: return held("diff over budget")
        if not self._auto: return held("auto-approval disabled")
        return {"action":"auto_approve","reason":"local policy green; not a release authorization","review":review}

    @staticmethod
    def rollback(artifact):
        # Existing API returns a plan, not proof of a restored deployment.
        return {"rolled_back_to":artifact.get("previous"),"at":artifact.get("built_at"),"verified":False}

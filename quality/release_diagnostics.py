"""Observable release-control incident detector. No merge or settings permissions."""

def inspect_release(pr, runs, reviews):
    findings=[]
    if not isinstance(pr,dict) or not isinstance(runs,list) or not isinstance(reviews,list):
        return {"status":"NOT CHECKED","findings":["malformed receipt"],"release_authorized":False}
    head=pr.get("head_sha")
    if not isinstance(head,str) or len(head)!=40 or any(c not in "0123456789abcdef" for c in head):
        return {"status":"NOT CHECKED","findings":["missing head"],"release_authorized":False}
    # Caller must fetch runs scoped to exactly this head directly from trusted GitHub.
    if not runs or any(not isinstance(r,dict) for r in runs):
        ci="NOT CHECKED"
    elif any(r.get("conclusion")=="failure" for r in runs):
        ci="FAIL"
    elif all(r.get("status")=="completed" and r.get("conclusion")=="success" for r in runs):
        ci="PASS"
    else:
        ci="NOT CHECKED"
    author_obj=pr.get("user")
    author=author_obj.get("login") if isinstance(author_obj,dict) else None
    latest={}
    for r in reviews:
        if not isinstance(r,dict): continue
        identity=r.get("user")
        user=identity.get("login") if isinstance(identity,dict) else None
        if isinstance(user,str) and isinstance(author,str) and user.casefold()!=author.casefold() and r.get("state") in ("APPROVED","CHANGES_REQUESTED","DISMISSED"):
            latest[user.casefold()]=r
    independent=any(r.get("state")=="APPROVED" and r.get("commit_id")==head for r in latest.values()) and not any(r.get("state")=="CHANGES_REQUESTED" for r in latest.values())
    if ci!="PASS": findings.append("CI "+ci)
    if not independent: findings.append("no recorded distinct approval on head")
    merged=pr.get("merged") is True
    if merged and findings:
        return {"status":"INCIDENT","findings":findings,"release_authorized":False}
    return {"status":"HOLD" if findings else "EVIDENCE PRESENT","findings":findings,"release_authorized":False}

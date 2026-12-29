"""Read-only release preflight. Never merges, never edits settings."""
import json
import re
import sys
from .pr_gate import api, CHECK, REPO

def protection_verdict(branch, protection, *, expected_app_id):
    """Strict classic branch protection contract. Ruleset equivalents require a
    separate audited evaluator; no assumption from partial or inaccessible data.
    The expected app ID comes from the trusted runner's configuration.
    """
    fail=lambda reason: {"status":"BLOCK","reason":reason,"release_authorized":False}
    if not isinstance(branch,dict) or branch.get("name")!="main":
        return fail("wrong/missing branch")
    if branch.get("protected") is not True:
        return fail("main not protected")
    commit=branch.get("commit")
    sha=commit.get("sha") if isinstance(commit,dict) else None
    if not isinstance(sha,str) or not re.fullmatch(r"[0-9a-f]{40}",sha):
        return fail("missing branch commit binding")
    if not isinstance(protection,dict):
        return fail("full protection receipt unavailable")
    if type(expected_app_id) is not int or expected_app_id<=0:
        return fail("missing pinned check app identity")
    def enabled(name,expected):
        item=protection.get(name)
        return isinstance(item,dict) and item.get("enabled") is expected
    if not enabled("enforce_admins",True):
        return fail("administrator bypass not ruled out")
    if not enabled("allow_force_pushes",False) or not enabled("allow_deletions",False):
        return fail("force push/deletion not blocked")
    checks=protection.get("required_status_checks")
    if not isinstance(checks,dict) or checks.get("strict") is not True or not isinstance(checks.get("checks"),list):
        return fail("strict required checks unavailable")
    matches=[c for c in checks["checks"] if isinstance(c,dict) and c.get("context")==CHECK]
    if len(matches)!=1 or type(matches[0].get("app_id")) is not int or matches[0]["app_id"]!=expected_app_id:
        return fail("required check missing, duplicated or wrong app")
    reviews=protection.get("required_pull_request_reviews")
    if not isinstance(reviews,dict) or type(reviews.get("required_approving_review_count")) is not int or reviews["required_approving_review_count"]<1:
        return fail("independent review requirement missing")
    if reviews.get("dismiss_stale_reviews") is not True or reviews.get("require_last_push_approval") is not True:
        return fail("stale or last-push approval can bypass")
    if "bypass_pull_request_allowances" not in reviews or reviews["bypass_pull_request_allowances"] not in ({},{"users":[],"teams":[],"apps":[]}):
        return fail("review bypass allowance")
    return {"status":"CONTROL EVIDENCE PRESENT","reason":"classic controls present; still need current PR checks, review, trusted caller and deployment policy","release_authorized":False}

def inspect(repo,expected_app_id,fetch=api):
    if not isinstance(repo,str) or not REPO.fullmatch(repo):
        return {"status":"BLOCK","reason":"invalid repository","release_authorized":False}
    path="repos/"+repo+"/branches/main"
    try:
        first=fetch(path)
        if not isinstance(first,dict) or first.get("protected") is not True:
            return protection_verdict(first,None,expected_app_id=expected_app_id)
        protection=fetch(path+"/protection")
        second=fetch(path)
        if first.get("commit",{}).get("sha")!=second.get("commit",{}).get("sha") or first.get("protected")!=second.get("protected"):
            return {"status":"BLOCK","reason":"branch changed during inspection","release_authorized":False}
        return protection_verdict(second,protection,expected_app_id=expected_app_id)
    except Exception:
        return {"status":"BLOCK","reason":"protection receipt unavailable","release_authorized":False}

def main():
    if len(sys.argv)!=3:
        result={"status":"BLOCK","reason":"requires repo and independently pinned app ID","release_authorized":False}
    else:
        try: expected=int(sys.argv[2])
        except ValueError: expected=None
        result=inspect(sys.argv[1],expected)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="CONTROL EVIDENCE PRESENT" else 1

if __name__=="__main__":
    raise SystemExit(main())

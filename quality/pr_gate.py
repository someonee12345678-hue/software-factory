"""Read-only, fail-closed pre-merge evidence checker. Run only from trusted main."""
import json
import re
import subprocess
import sys

CHECK = "factory-release-ci"
HEX = re.compile(r"[0-9a-f]{40}\Z")
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
PROTECTED = (".github/", "quality/", "tools/", "infra/", "security/", "secrets/")
PROTECTED_FILES = {"AGENTS.md", "config.json"}

def api(path):
    return json.loads(subprocess.check_output(
        ["gh", "api", "--hostname", "github.com", "--method", "GET", path],
        text=True, timeout=30, stderr=subprocess.DEVNULL))

def snapshot(pr):
    return (pr["head"]["sha"], pr["base"]["sha"], pr["merge_commit_sha"],
            pr["state"], pr["draft"], pr["mergeable"], pr["base"]["ref"],
            pr["user"]["login"], pr["changed_files"])

def evaluate(pr, checks, reviews, paths, owner, writers):
    head, base, merge, state, draft, mergeable, branch, author, count = snapshot(pr)
    if any(not isinstance(s, str) or not HEX.fullmatch(s) for s in (head, base, merge)):
        return "BLOCK: missing commit identity"
    if state != "open" or draft is not False or mergeable is not True or branch != "main":
        return "BLOCK: PR not ready for main"
    if type(count) is not int or count < 1 or len(paths) != count or len(set(paths)) != count:
        return "BLOCK: incomplete changed-file receipt"
    # Never trust a check attached to a different revision or an arbitrary app.
    rows = checks["check_runs"]
    if checks["total_count"] != len(rows):
        return "BLOCK: incomplete CI receipt"
    if any(not isinstance(row, dict) for row in rows):
        return "BLOCK: malformed CI receipt"
    matching = [r for r in rows if r.get("name") == CHECK]
    if len(matching) != 1:
        return "BLOCK: absent or ambiguous CI"
    r = matching[0]
    if (r.get("head_sha") != merge or r.get("status") != "completed"
            or r.get("conclusion") != "success"
            or (r.get("app") or {}).get("slug") != "github-actions"):
        return "BLOCK: CI not successful on current test merge commit"
    latest = {}
    for review in reviews:  # GitHub REST returns chronological reviews.
        user = review["user"]["login"].casefold()
        if review["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            latest[user] = review
    author = author.casefold()
    if any(r["state"] == "CHANGES_REQUESTED" and u in writers for u, r in latest.items()):
        return "BLOCK: unresolved requested changes"
    approved = {u for u, r in latest.items() if u in writers and u != author
                and r["state"] == "APPROVED" and r["commit_id"] == head}
    if not approved:
        return "BLOCK: no distinct authorized reviewer on current head"
    if any(p in PROTECTED_FILES or p.startswith(PROTECTED) for p in paths):
        if owner.casefold() not in approved:
            return "BLOCK: protected change requires separate owner approval"
    return "PASS: CI and review evidence; not a merge authorization"

def read_pages(path, limit=10):
    # Explicit bounded pagination; a full last page means completeness unknown.
    pages = []
    for i in range(1, limit + 1):
        sep = "&" if "?" in path else "?"
        rows = api(f"{path}{sep}per_page=100&page={i}")
        if not isinstance(rows, list):
            raise ValueError("invalid page")
        pages.extend(rows)
        if len(rows) < 100:
            return pages
    raise ValueError("receipt exceeds page bound")

def main(args):
    if len(args) != 2 or not REPO.fullmatch(args[0]) or not args[1].isdigit():
        print("BLOCK: usage: pr_gate.py OWNER/REPO PR_NUMBER")
        return 2
    repo, number = args
    root = f"repos/{repo}"
    path = f"{root}/pulls/{number}"
    try:
        pr = api(path)
        snap = snapshot(pr)
        merge = snap[2]
        if not isinstance(merge, str) or not HEX.fullmatch(merge):
            raise ValueError("test merge unavailable")
        checks = api(f"{root}/commits/{merge}/check-runs?filter=all&per_page=100")
        reviews = read_pages(path + "/reviews")
        changes = read_pages(path + "/files")
        paths = [f["filename"] for f in changes]
        # A rename out of a protected path must not bypass the owner rule.
        for change in changes:
            old = change.get("previous_filename", "")
            if old in PROTECTED_FILES or old.startswith(PROTECTED):
                paths[paths.index(change["filename"])] = old
        writers = set()
        for user in {r["user"]["login"] for r in reviews}:
            if not re.fullmatch(r"[A-Za-z0-9-]+(?:\[bot\])?", user):
                raise ValueError("invalid reviewer")
            receipt = api(f"{root}/collaborators/{user}/permission")
            if receipt["permission"] in ("admin", "maintain", "write"):
                writers.add(user.casefold())
        verdict = evaluate(pr, checks, reviews, paths, repo.split("/")[0], writers)
        if snapshot(api(path)) != snap:
            verdict = "BLOCK: PR changed during inspection"
        print(verdict)
        return 0 if verdict.startswith("PASS:") else 1
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError):
        print("BLOCK: GitHub receipt unavailable or malformed")
        return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

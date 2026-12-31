"""Copies passed tools from GitHub's expiring storage into a private draft release.

Never runs, publishes or deletes anything. Python standard library and `gh` only.
  plan <out.json>          picks the copies that have no permanent copy yet
  verify <plan.json> <dir> checks every downloaded ZIP against GitHub's own checksum
"""
import hashlib, json, os, pathlib, re, subprocess, sys

WANTED = re.compile(r"(catalogue-[a-z0-9-]+-(first|repeat)-\d+|native-opa-(first|repeat)-\d+|game-factory-godot)")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")

def pick(artifacts, release_assets, good_runs):
    """Newest copy of each wanted name, from a passed run on main, that no release holds."""
    held = {a.get("digest") for a in release_assets}
    newest = {}
    for a in artifacts:
        run = a.get("workflow_run") or {}
        if a.get("expired") or not WANTED.fullmatch(a["name"]) or run.get("head_branch") != "main": continue
        if a["name"] not in newest or a["created_at"] > newest[a["name"]]["created_at"]: newest[a["name"]] = a
    out = []
    for a in sorted(newest.values(), key=lambda x: x["name"]):
        if a["workflow_run"]["id"] not in good_runs or a.get("digest") in held: continue
        if not DIGEST.fullmatch(a.get("digest") or ""): raise ValueError("no checksum: " + a["name"])
        out.append({"id": a["id"], "file": a["name"] + ".zip", "digest": a["digest"], "size": a["size_in_bytes"],
                    "run": a["workflow_run"]["id"], "commit": a["workflow_run"]["head_sha"], "expires": a["expires_at"]})
    return out

def verify(plan, folder):
    folder = pathlib.Path(folder); names = {p.name for p in folder.iterdir()}
    if names != {x["file"] for x in plan}: raise ValueError("files don't match the plan")
    for x in plan:
        with (folder / x["file"]).open("rb") as f: got = "sha256:" + hashlib.file_digest(f, "sha256").hexdigest()
        if got != x["digest"]: raise ValueError("checksum differs: " + x["file"])

def pages(path, key=None):
    text = subprocess.run(["gh", "api", "--paginate", "--slurp", path], check=True, capture_output=True, text=True).stdout
    return [item for page in json.loads(text) for item in (page[key] if key else page)]

def main(argv):
    if argv[:1] == ["verify"] and len(argv) == 3:
        verify(json.loads(pathlib.Path(argv[1]).read_text()), argv[2]); return
    if argv[:1] != ["plan"] or len(argv) != 2: raise SystemExit(__doc__)
    repo = "repos/" + os.environ["GITHUB_REPOSITORY"]
    artifacts = pages(repo + "/actions/artifacts?per_page=100", "artifacts")
    assets = [a for r in pages(repo + "/releases?per_page=100") for a in r["assets"]]
    good = set()
    for run in {a["workflow_run"]["id"] for a in artifacts if WANTED.fullmatch(a["name"])}:
        # The OPA run failed only at archiving, after its stage and verify jobs passed. So look at jobs, not the run.
        jobs = pages(f"{repo}/actions/runs/{run}/jobs?per_page=100", "jobs")
        work = [j for j in jobs if j["name"].startswith(("stage", "game-factory", "verify"))]
        if work and all(j["conclusion"] == "success" for j in work): good.add(run)
    plan = pick(artifacts, assets, good)
    pathlib.Path(argv[1]).write_text(json.dumps(plan, indent=1))
    print(f"to keep: {len(plan)}"); [print("-", x["file"], x["expires"]) for x in plan]

if __name__ == "__main__":
    main(sys.argv[1:])

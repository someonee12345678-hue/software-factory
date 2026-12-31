"""The server's swarm. Many small workers, one queue, no AI and no keys.
swarm.py add jobs.json | run [workers] | status | words words.json
A job is claimed by one worker at a time. A dead worker's job comes back after 5 minutes. Three failed tries: parked, with the reason.
Polite: one page at a time from each site, and a site that says no to robots is left alone."""
import hashlib, html.parser, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
HOME = pathlib.Path(os.environ.get("SWARM_HOME", "/srv/factory")); ME = "course-vault-reader/1.0"; LEASE = 300; BIG = 60_000_000; GAP = 3

class No(Exception): "The site said no. Don't try again."

def db():
    HOME.mkdir(parents=True, exist_ok=True); c = sqlite3.connect(HOME / "queue.db", timeout=60, isolation_level=None)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, link TEXT, host TEXT, state TEXT DEFAULT 'WAITING', who TEXT, until REAL DEFAULT 0, tries INT DEFAULT 0, note TEXT DEFAULT '', sha TEXT, size INT, got TEXT)")
    return c

def add(c, jobs):
    for j in jobs: c.execute("INSERT OR IGNORE INTO jobs(id,link,host) VALUES(?,?,?)", (j["id"], j["link"], urllib.parse.urlsplit(j["link"]).netloc.lower()))

def claim(c, who, now=None):
    now = now or time.time()
    c.execute("BEGIN IMMEDIATE")
    try:
        c.execute("UPDATE jobs SET state='PARKED', note='gave up after 3 tries: '||note WHERE state='CLAIMED' AND until<? AND tries>=3", (now,))
        row = c.execute("""SELECT id,link,tries+1 FROM jobs j WHERE (state='WAITING' OR (state='CLAIMED' AND until<?)) AND tries<3
            AND NOT EXISTS(SELECT 1 FROM jobs k WHERE k.host=j.host AND ((k.state='CLAIMED' AND k.until>=?) OR (k.state!='CLAIMED' AND k.until>?))) ORDER BY tries,id LIMIT 1""", (now, now, now)).fetchone()
        if row: c.execute("UPDATE jobs SET state='CLAIMED', who=?, until=?, tries=tries+1 WHERE id=?", (who, now + LEASE, row[0]))
        c.execute("COMMIT"); return row
    except BaseException: c.execute("ROLLBACK"); raise

def finish(c, id, who, state, note="", sha=None, size=None):
    return c.execute("UPDATE jobs SET state=?, note=?, sha=?, size=?, got=?, until=? WHERE id=? AND who=? AND state='CLAIMED'", (state, note[:200], sha, size, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), time.time() + GAP, id, who)).rowcount == 1

class Text(html.parser.HTMLParser):
    def __init__(s): super().__init__(); s.out = []; s.skip = 0
    def handle_starttag(s, t, a):
        if t in ("script", "style", "noscript"): s.skip += 1
        elif t in ("p", "div", "li", "br", "tr", "h1", "h2", "h3", "h4", "td"): s.out.append("\n")
    def handle_endtag(s, t):
        if t in ("script", "style", "noscript") and s.skip: s.skip -= 1
    def handle_data(s, d):
        if not s.skip: s.out.append(d)

def get(link):
    u = urllib.parse.urlsplit(link); ask = lambda x: urllib.request.urlopen(urllib.request.Request(x, headers={"User-Agent": ME}), timeout=60)
    r = urllib.robotparser.RobotFileParser()
    try: r.parse(ask(f"{u.scheme}://{u.netloc}/robots.txt").read(500_000).decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403): raise No("the site doesn't let robots in")
        r.parse([])
    if not r.can_fetch(ME, link): raise No("the site doesn't want robots on this page")
    try: a = ask(link); b = a.read(BIG + 1)
    except urllib.error.HTTPError as e:
        if e.code in (401, 402, 403, 404, 410, 429, 451): raise No(f"the site answered {e.code}")
        raise
    if len(b) > BIG: raise No("too big")
    return b, a.headers.get_content_type(), a.headers.get_content_charset() or "utf-8"

def text(b, path, charset="utf-8"):
    if b[:5] == b"%PDF-":
        if shutil.which("pdftotext"): return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, timeout=240).stdout.decode("utf-8", "replace")
        import pypdf; return "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(str(path)).pages)
    t = Text(); t.feed(b.decode(charset, "replace")); return "".join(t.out)

def work(who, fetch=get, stop=None):
    c = db(); idle = 0
    while idle < 40 and not (stop and stop()):
        j = claim(c, who)
        if not j:
            if not c.execute("SELECT 1 FROM jobs WHERE state IN('WAITING','CLAIMED') LIMIT 1").fetchone(): return
            idle += 1; time.sleep(1); continue
        idle = 0; id, link, tries = j
        try:
            b, kind, cs = fetch(link); sha = hashlib.sha256(b).hexdigest(); (HOME / "originals").mkdir(exist_ok=True); (HOME / "text").mkdir(exist_ok=True)
            p = HOME / "originals" / (sha + (".pdf" if b[:5] == b"%PDF-" else ".html")); p.write_bytes(b); t = text(b, p, cs)
            (HOME / "text" / (id + ".txt")).write_text(t, encoding="utf-8"); finish(c, id, who, "DONE", "" if len(t.strip()) > 400 else "almost no text: a scan, or made by script", sha, len(b))
        except No as e: finish(c, id, who, "PARKED", str(e))
        except Exception as e: finish(c, id, who, "PARKED" if tries >= 3 else "WAITING", f"{type(e).__name__}: {e}")

flat = lambda s: re.sub(r"[^a-z0-9]+", " ", re.sub(r"-\s*\n\s*", "", s).lower().replace("\u2019", "").replace("'", "")).strip()
def words(rows):
    out = []
    for r in rows:
        p = HOME / "text" / (r["id"] + ".txt")
        out.append({**r, "result": "NO TEXT" if not p.exists() else "FOUND" if f" {flat(r['words'])} " in f" {flat(p.read_text(encoding='utf-8'))} " else "NOT FOUND"})
    return out

if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]; c = db()
    if a[0] == "add": add(c, json.load(open(a[1])))
    if a[0] == "run":
        ts = [threading.Thread(target=work, args=(f"w{i}",)) for i in range(int((a + ["16"])[1]))]; [t.start() for t in ts]; [t.join() for t in ts]
    if a[0] == "words":
        o = words(json.load(open(a[1]))); (HOME / "words.json").write_text(json.dumps(o, indent=1))
        for r in o:
            if r["result"] != "FOUND": print(r["result"], r["id"], "|", r["words"][:70])
        print({k: sum(r["result"] == k for r in o) for k in ("FOUND", "NOT FOUND", "NO TEXT")})
    else:
        for r in c.execute("SELECT state,id,size,tries,note FROM jobs ORDER BY state,id"): print(*r)

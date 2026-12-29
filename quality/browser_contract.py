"""Optional Playwright check of the actual factory HTTP handler, synthetic data only.

No external websites, AI apps, provider credentials, production worker or persistent queue.
One temporary loopback HTTP fixture, shut down at the end. No installation is attempted.
Run from parent directory: python -m factory.quality.browser_contract
"""
import json
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from http.server import HTTPServer
from factory.server.app import FactoryApp, make_handler
from factory.core.queue import JobQueue

def run():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"status":"NOT CHECKED","reason":"Playwright Python package missing"}
    with tempfile.TemporaryDirectory(prefix="factory-browser-contract-") as tmp:
        app=object.__new__(FactoryApp)
        app._config={"telephony":{"webhook_secret":"synthetic-test"}}
        app._events=set()
        app._lock=threading.Lock()
        app.queue=JobQueue(state_path=str(Path(tmp)/"queue.json"))
        server=HTTPServer(("127.0.0.1",0),make_handler(app))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        origin=f"http://127.0.0.1:{server.server_port}"
        browser=None
        try:
            with sync_playwright() as p:
                executable=shutil.which("chromium") or shutil.which("chromium-browser")
                if not executable and not Path(p.chromium.executable_path).exists():
                    return {"status":"NOT CHECKED","reason":"Chromium not provisioned"}
                browser=p.chromium.launch(executable_path=executable,headless=True,timeout=15000)
                try:
                    context=browser.new_context(viewport={"width":390,"height":844},
                          is_mobile=True,has_touch=True,service_workers="block")
                    # Only our synthetic loopback origin may receive requests.
                    context.route("**/*",lambda route: route.continue_() if
                                  route.request.url.startswith(origin+"/") else route.abort())
                    page=context.new_page()
                    page.goto(origin+"/health",timeout=10000)
                    data=page.evaluate("""async () => {
                      const req=async (path,options)=>{const r=await fetch(path,options); return [r.status,await r.json()]};
                      const payload={method:'POST',headers:{'X-Factory-Signature':'synthetic-test','X-Event-Id':'synthetic-event'},body:JSON.stringify({text:'synthetic'})};
                      return {health:await req('/health'),bad:await req('/webhook',{...payload,headers:{...payload.headers,'X-Factory-Signature':'wrong'}}),
                        first:await req('/webhook',payload),duplicate:await req('/webhook',payload),queue:await req('/queue')};
                    }""")
                    checks={"health":data["health"]==[200,{"ok":True}],
                            "bad_signature":data["bad"][0]==401,
                            "submit":data["first"][0]==202 and data["first"][1]["position"]==1,
                            "duplicate":data["duplicate"][0]==409,
                            "queue":data["queue"]==[200,{"depth":1}]}
                    return {"status":"PASS" if all(checks.values()) else "FAIL",
                            "scope":"Chromium mobile viewport, real factory HTTP contract; not Android hardware or rendered app UI",
                            "checks":checks,"browser_version":browser.version}
                finally:
                    browser.close()
        except Exception as e:
            return {"status":"FAIL" if browser is not None else "NOT CHECKED",
                    "reason":"browser/fixture error: "+type(e).__name__}
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

if __name__=="__main__":
    r=run()
    print(json.dumps(r,indent=2))
    sys.exit(0 if r["status"]=="PASS" else 1 if r["status"]=="FAIL" else 2)

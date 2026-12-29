"""Real loopback HTTP consumer contract, using only the standard library.

Temporary fixture uses the actual factory handler; no production worker or provider.
"""
import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path
from http.server import HTTPServer
from factory.server.app import FactoryApp, make_handler
from factory.core.queue import JobQueue

def run():
    with tempfile.TemporaryDirectory(prefix="factory-http-contract-") as tmp:
        app=object.__new__(FactoryApp)
        app._config={"telephony":{"webhook_secret":"synthetic-test"}}
        app._events=set()
        app._lock=threading.Lock()
        app.queue=JobQueue(state_path=str(Path(tmp)/"queue.json"))
        server=HTTPServer(("127.0.0.1",0),make_handler(app))
        t=threading.Thread(target=server.serve_forever,daemon=True)
        t.start()
        def request(method,path,body=None,headers=None):
            connection=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
            try:
                connection.request(method,path,body,headers or {})
                response=connection.getresponse()
                return response.status,json.loads(response.read())
            finally:
                connection.close()
        h={"X-Factory-Signature":"synthetic-test","X-Event-Id":"synthetic-event"}
        try:
            checks={}
            checks["health"]=request("GET","/health")== (200,{"ok":True})
            checks["unknown_route"]=request("GET","/unknown")[0]==404
            checks["bad_signature"]=request("POST","/webhook",'{"text":"x"}',{**h,"X-Factory-Signature":"wrong"})[0]==401
            checks["missing_id"]=request("POST","/webhook",'{"text":"x"}',{"X-Factory-Signature":"synthetic-test"})[0]==400
            checks["bad_json"]=request("POST","/webhook","{broken",h)[0]==400
            checks["submit"]=request("POST","/webhook",'{"text":"x"}',h)[0]==202
            checks["duplicate"]=request("POST","/webhook",'{"text":"x"}',h)[0]==409
            checks["queue"]=request("GET","/queue")== (200,{"depth":1})
            checks["nontext_rejected"]=request("POST","/webhook",'{"text":42}',{**h,"X-Event-Id":"synthetic-other"})[0]==400
            return {"status":"PASS" if all(checks.values()) else "FAIL","checks":checks,
                    "scope":"real loopback HTTP synthetic fixture, not browser or provider"}
        finally:
            server.shutdown()
            server.server_close()
            t.join(timeout=5)

if __name__=="__main__":
    r=run()
    print(json.dumps(r,indent=2))
    sys.exit(0 if r["status"]=="PASS" else 1)

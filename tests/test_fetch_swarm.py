import os, sys, tempfile, threading, time, unittest, pathlib
os.environ["SWARM_HOME"] = tempfile.mkdtemp(); sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "server" / "swarm"))
import swarm as s
class Swarm(unittest.TestCase):
    def setUp(self): s.HOME = pathlib.Path(tempfile.mkdtemp()); s.GAP = 0; self.c = s.db()
    def fill(self, n, hosts=999): s.add(self.c, [{"id": f"j{i:03}", "link": f"https://h{i % hosts}.test/{i}"} for i in range(n)])
    def crew(self, n, f): t = [threading.Thread(target=s.work, args=(f"w{i}", f)) for i in range(n)]; [x.start() for x in t]; [x.join() for x in t]
    def state(self): return dict(self.c.execute("SELECT state,count(*) FROM jobs GROUP BY state").fetchall())
    def test_sixteen_workers_never_do_a_job_twice(self):
        self.fill(200); seen = []; self.crew(16, lambda l: (seen.append(l), (b"<p>" + b"word " * 200, "text/html", "utf-8"))[1])
        self.assertEqual((len(seen), len(set(seen)), self.state()), (200, 200, {"DONE": 200}))
    def test_one_page_at_a_time_from_each_site(self):
        self.fill(24, 3); now, worst, lock = {}, [0], threading.Lock()
        def f(l):
            h = l.split("/")[2]
            with lock: now[h] = now.get(h, 0) + 1; worst[0] = max(worst[0], now[h])
            time.sleep(.02)
            with lock: now[h] -= 1
            return b"x", "text/html", "utf-8"
        self.crew(16, f); self.assertEqual((worst[0], self.state()), (1, {"DONE": 24}))
    def test_dead_workers_job_comes_back_and_the_dead_one_cannot_finish_it(self):
        self.fill(1); t = time.time(); self.assertTrue(s.claim(self.c, "dead", t)); self.assertIsNone(s.claim(self.c, "b", t + 10)); self.assertTrue(s.claim(self.c, "b", t + 301))
        self.assertFalse(s.finish(self.c, "j000", "dead", "DONE")); self.assertTrue(s.finish(self.c, "j000", "b", "DONE"))
    def test_three_tries_then_parked_and_a_no_is_never_retried(self):
        self.fill(2); n = {}
        def f(l):
            n[l] = n.get(l, 0) + 1
            if l.endswith("/0"): raise s.No("no")
            raise OSError("down")
        self.crew(4, f); self.assertEqual((sorted(n.values()), self.state()), ([1, 3], {"PARKED": 2}))
    def test_words(self):
        (s.HOME / "text").mkdir(); (s.HOME / "text/a.txt").write_text("The judge\u2019s rea-\nson  is \u201cbinding\u201d on lower\ncourts.")
        r = s.words([{"id": "a", "words": "judge's reason is binding on"}, {"id": "a", "words": "is never binding"}, {"id": "b", "words": "x"}]); self.assertEqual([x["result"] for x in r], ["FOUND", "NOT FOUND", "NO TEXT"])
if __name__ == "__main__": unittest.main()

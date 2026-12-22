import pathlib
p = pathlib.Path.home() / 'factory/factory/server.py'
s = p.read_text()
i = s.find("    def drain_once")
j = s.find("    def poll_watcher_once", i)
assert i != -1 and j != -1
pathlib.Path.home().joinpath("factory/head.txt").write_text(s[:i])
pathlib.Path.home().joinpath("factory/tail.txt").write_text(s[j:])
print("SPLIT-OK")

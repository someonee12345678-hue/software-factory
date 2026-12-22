import pathlib
p = pathlib.Path.home() / "factory/factory/server.py"
s = p.read_text()
print("drain found:", "def drain_once" in s)
print("phone_bridge init:", "self.phone_bridge = PhoneBridgeLane" in s)

extends SceneTree
var failures: Array[String] = []
var passed: int = 0

func check(condition: bool, label: String) -> void:
	if condition:
		passed += 1
	else:
		failures.append(label)

func terrain(seed_value: int) -> Array[int]:
	var rng = RandomNumberGenerator.new()
	rng.seed = seed_value
	var tiles: Array[int] = []
	for i in range(64):
		tiles.append(rng.randi_range(0, 2))
	return tiles

func _initialize() -> void:
	check(terrain(312) == terrain(312), "seed replay")
	check(terrain(312) != terrain(313), "seed separation")
	var tiles = terrain(312)
	check(tiles.size() == 64 and tiles.all(func(v): return v >= 0 and v <= 2), "tile bounds")
	var world = {"tiles": tiles, "resources": 8, "buildings": 0}
	if world.resources >= 3:
		world.resources -= 3
		world.buildings += 1
	check(world.resources == 5 and world.buildings == 1, "resource conservation")
	var raw = JSON.stringify(world)
	var decoded = JSON.parse_string(raw)
	check(decoded is Dictionary and decoded.get("resources") == 5 and decoded.get("tiles").size() == 64, "state serialization")
	var path = AStarGrid2D.new()
	path.region = Rect2i(0, 0, 5, 5)
	path.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER
	path.update()
	path.set_point_solid(Vector2i(2, 2))
	var route = path.get_id_path(Vector2i(0, 0), Vector2i(4, 4))
	check(route.size() == 9 and not route.has(Vector2i(2, 2)), "navigation")
	for y in range(5):
		path.set_point_solid(Vector2i(2, y))
	check(path.get_id_path(Vector2i(0, 0), Vector2i(4, 4)).is_empty(), "unreachable route")
	print("FACTORY_GAME_PROBE " + JSON.stringify({"passed": passed, "total": 7, "failures": failures}))
	quit(0 if failures.is_empty() and passed == 7 else 1)

import json

def test_story_graph_is_valid():
    with open("story.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    nodes = {n["id"]: n for n in data["nodes"]}
    assert data["start"] in nodes, "Start node missing"

    # All next IDs resolve
    for n in nodes.values():
        for ch in n.get("choices", []):
            assert ch["next"] in nodes, f"Choice from {n['id']} -> {ch['next']} is missing"

    # No node without choices except endings (heuristic: ids containing 'end')
    for n in nodes.values():
        if not n.get("choices") and "end" not in n["id"]:
            raise AssertionError(f"Non-ending node without choices: {n['id']}")

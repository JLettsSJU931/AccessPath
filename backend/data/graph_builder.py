import os
import json
import math

PROCESSED_DIR = "backend/data/processed"

INFRASTRUCTURE_NODES = [
    # --- MERION HALL ---
    {"id": "merion_f0_hall_main", "building": "Merion", "floor": 0, "label": "Basement Main Corridor", "type": "hallway", "accessible": True, "canvas_x": 795.0, "canvas_y": 420.0},
    {"id": "merion_f0_elev", "building": "Merion", "floor": 0, "label": "Merion Elevator (Basement)", "type": "elevator", "accessible": True, "canvas_x": 795.0, "canvas_y": 280.0},
    {"id": "merion_f0_stairs_e", "building": "Merion", "floor": 0, "label": "Merion East Stairs (Basement)", "type": "stairs", "accessible": False, "canvas_x": 965.0, "canvas_y": 330.0},

    {"id": "merion_f1_entrance", "building": "Merion", "floor": 1, "label": "Merion Main Accessible Entrance", "type": "entrance", "accessible": True, "canvas_x": 420.0, "canvas_y": 450.0},
    {"id": "merion_f1_hall_nw", "building": "Merion", "floor": 1, "label": "Floor 1 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 250.0, "canvas_y": 220.0},
    {"id": "merion_f1_hall_ne", "building": "Merion", "floor": 1, "label": "Floor 1 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 780.0, "canvas_y": 220.0},
    {"id": "merion_f1_hall_mid_e", "building": "Merion", "floor": 1, "label": "Floor 1 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 780.0, "canvas_y": 340.0},
    {"id": "merion_f1_hall_se", "building": "Merion", "floor": 1, "label": "Floor 1 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 850.0, "canvas_y": 650.0},
    {"id": "merion_f1_hall_s", "building": "Merion", "floor": 1, "label": "Floor 1 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 730.0},
    {"id": "merion_f1_elev", "building": "Merion", "floor": 1, "label": "Merion Elevator (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 785.0, "canvas_y": 325.0},
    {"id": "merion_f1_stairs_nw", "building": "Merion", "floor": 1, "label": "Merion NW Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 165.0, "canvas_y": 215.0},
    {"id": "merion_f1_stairs_se", "building": "Merion", "floor": 1, "label": "Merion SE Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 775.0, "canvas_y": 815.0},

    {"id": "merion_f2_hall_nw", "building": "Merion", "floor": 2, "label": "Floor 2 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 250.0, "canvas_y": 220.0},
    {"id": "merion_f2_hall_ne", "building": "Merion", "floor": 2, "label": "Floor 2 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 780.0, "canvas_y": 220.0},
    {"id": "merion_f2_hall_mid_e", "building": "Merion", "floor": 2, "label": "Floor 2 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 780.0, "canvas_y": 340.0},
    {"id": "merion_f2_hall_se", "building": "Merion", "floor": 2, "label": "Floor 2 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 850.0, "canvas_y": 650.0},
    {"id": "merion_f2_hall_s", "building": "Merion", "floor": 2, "label": "Floor 2 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 730.0},
    {"id": "merion_f2_elev", "building": "Merion", "floor": 2, "label": "Merion Elevator (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 785.0, "canvas_y": 325.0},
    {"id": "merion_f2_stairs_nw", "building": "Merion", "floor": 2, "label": "Merion NW Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 180.0, "canvas_y": 220.0},
    {"id": "merion_f2_stairs_se", "building": "Merion", "floor": 2, "label": "Merion SE Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 780.0, "canvas_y": 815.0},

    {"id": "merion_f3_hall_nw", "building": "Merion", "floor": 3, "label": "Floor 3 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 230.0, "canvas_y": 220.0},
    {"id": "merion_f3_hall_n", "building": "Merion", "floor": 3, "label": "Floor 3 North Corridor", "type": "hallway", "accessible": True, "canvas_x": 550.0, "canvas_y": 220.0},
    {"id": "merion_f3_hall_mid_e", "building": "Merion", "floor": 3, "label": "Floor 3 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 780.0, "canvas_y": 340.0},
    {"id": "merion_f3_hall_se", "building": "Merion", "floor": 3, "label": "Floor 3 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 815.0, "canvas_y": 650.0},
    {"id": "merion_f3_elev", "building": "Merion", "floor": 3, "label": "Merion Elevator (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 785.0, "canvas_y": 325.0},
    {"id": "merion_f3_stairs_nw", "building": "Merion", "floor": 3, "label": "Merion NW Stairs (Floor 3)", "type": "stairs", "accessible": False, "canvas_x": 175.0, "canvas_y": 220.0},

    # --- MANDEVILLE HALL ---
    {"id": "mandeville_f1_hall_w", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 615.0},
    {"id": "mandeville_f1_entrance", "building": "Mandeville", "floor": 1, "label": "Mandeville Central Lobby Entrance", "type": "entrance", "accessible": True, "canvas_x": 510.0, "canvas_y": 540.0},
    {"id": "mandeville_f1_elev", "building": "Mandeville", "floor": 1, "label": "Mandeville Central Elevators (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 510.0},
    {"id": "mandeville_f1_hall_e", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 720.0, "canvas_y": 540.0},
    {"id": "mandeville_f1_ramp", "building": "Mandeville", "floor": 1, "label": "Auditorium Accessible Ramp", "type": "ramp", "accessible": True, "canvas_x": 860.0, "canvas_y": 240.0},
    {"id": "mandeville_f1_lift", "building": "Mandeville", "floor": 1, "label": "Auditorium Stage Platform Lift", "type": "elevator", "accessible": True, "canvas_x": 945.0, "canvas_y": 350.0},

    {"id": "mandeville_f2_hall_w", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 615.0},
    {"id": "mandeville_f2_lobby", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 Central Bridge", "type": "hallway", "accessible": True, "canvas_x": 510.0, "canvas_y": 540.0},
    {"id": "mandeville_f2_elev", "building": "Mandeville", "floor": 2, "label": "Mandeville Central Elevators (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 510.0},
    {"id": "mandeville_f2_hall_e", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 780.0, "canvas_y": 510.0},

    {"id": "mandeville_f3_hall_w", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 615.0},
    {"id": "mandeville_f3_lobby", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 Central Bridge", "type": "hallway", "accessible": True, "canvas_x": 510.0, "canvas_y": 540.0},
    {"id": "mandeville_f3_elev", "building": "Mandeville", "floor": 3, "label": "Mandeville Central Elevators (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 510.0},
    {"id": "mandeville_f3_hall_e", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 780.0, "canvas_y": 510.0},
]

MANUAL_EDGES = [
    ("merion_f0_hall_main", "merion_f0_elev", "hallway", True),
    ("merion_f0_hall_main", "merion_f0_stairs_e", "stairs", False),
    ("merion_f1_entrance", "merion_f1_hall_nw", "hallway", True),
    ("merion_f1_entrance", "merion_f1_hall_s", "hallway", True),
    ("merion_f1_hall_nw", "merion_f1_hall_ne", "hallway", True),
    ("merion_f1_hall_ne", "merion_f1_hall_mid_e", "hallway", True),
    ("merion_f1_hall_mid_e", "merion_f1_elev", "hallway", True),
    ("merion_f1_hall_mid_e", "merion_f1_hall_se", "hallway", True),
    ("merion_f1_hall_se", "merion_f1_hall_s", "hallway", True),
    ("merion_f1_hall_nw", "merion_f1_stairs_nw", "stairs", False),
    ("merion_f1_hall_s", "merion_f1_stairs_se", "stairs", False),
    ("merion_f2_hall_nw", "merion_f2_hall_ne", "hallway", True),
    ("merion_f2_hall_ne", "merion_f2_hall_mid_e", "hallway", True),
    ("merion_f2_hall_mid_e", "merion_f2_elev", "hallway", True),
    ("merion_f2_hall_mid_e", "merion_f2_hall_se", "hallway", True),
    ("merion_f2_hall_se", "merion_f2_hall_s", "hallway", True),
    ("merion_f2_hall_nw", "merion_f2_stairs_nw", "stairs", False),
    ("merion_f2_hall_s", "merion_f2_stairs_se", "stairs", False),
    ("merion_f3_hall_nw", "merion_f3_hall_n", "hallway", True),
    ("merion_f3_hall_n", "merion_f3_hall_mid_e", "hallway", True),
    ("merion_f3_hall_mid_e", "merion_f3_elev", "hallway", True),
    ("merion_f3_hall_mid_e", "merion_f3_hall_se", "hallway", True),
    ("merion_f3_hall_nw", "merion_f3_stairs_nw", "stairs", False),
    ("merion_f0_elev", "merion_f1_elev", "elevator", True),
    ("merion_f1_elev", "merion_f2_elev", "elevator", True),
    ("merion_f2_elev", "merion_f3_elev", "elevator", True),
    ("merion_f1_stairs_nw", "merion_f2_stairs_nw", "stairs", False),
    ("merion_f2_stairs_nw", "merion_f3_stairs_nw", "stairs", False),
    ("merion_f1_stairs_se", "merion_f2_stairs_se", "stairs", False),
    ("mandeville_f1_hall_w", "mandeville_f1_entrance", "hallway", True),
    ("mandeville_f1_entrance", "mandeville_f1_elev", "hallway", True),
    ("mandeville_f1_elev", "mandeville_f1_hall_e", "hallway", True),
    ("mandeville_f1_hall_e", "mandeville_f1_ramp", "ramp", True),
    ("mandeville_f1_ramp", "mandeville_f1_lift", "elevator", True),
    ("mandeville_f2_hall_w", "mandeville_f2_lobby", "hallway", True),
    ("mandeville_f2_lobby", "mandeville_f2_elev", "hallway", True),
    ("mandeville_f2_elev", "mandeville_f2_hall_e", "hallway", True),
    ("mandeville_f3_hall_w", "mandeville_f3_lobby", "hallway", True),
    ("mandeville_f3_lobby", "mandeville_f3_elev", "hallway", True),
    ("mandeville_f3_elev", "mandeville_f3_hall_e", "hallway", True),
    ("mandeville_f1_elev", "mandeville_f2_elev", "elevator", True),
    ("mandeville_f2_elev", "mandeville_f3_elev", "elevator", True),
]

def euclidean(n1: dict, n2: dict) -> float:
    return math.hypot(n1["canvas_x"] - n2["canvas_x"], n1["canvas_y"] - n2["canvas_y"])

def build_campus_graph():
    nodes = list(INFRASTRUCTURE_NODES)
    for bldg_file in ["merion_nodes.json", "mandeville_nodes.json"]:
        path = os.path.join(PROCESSED_DIR, bldg_file)
        if os.path.exists(path):
            with open(path) as f:
                nodes.extend(json.load(f))

    node_map = {n["id"]: n for n in nodes}
    edges = []

    for src, dst, edge_type, accessible in MANUAL_EDGES:
        if src in node_map and dst in node_map:
            dist = 35.0 if edge_type in ("elevator", "stairs") else round(euclidean(node_map[src], node_map[dst]), 2)
            edges.append({
                "source": src,
                "target": dst,
                "distance": dist,
                "edge_type": edge_type,
                "accessible": accessible,
                "is_active": True
            })

    hallway_nodes = [n for n in nodes if n["type"] in ("hallway", "entrance")]
    room_nodes = [n for n in nodes if n["type"] == "room"]

    for room in room_nodes:
        candidates = [
            h for h in hallway_nodes
            if h["building"] == room["building"] and h["floor"] == room["floor"]
        ]
        if not candidates:
            continue
        nearest_hall = min(candidates, key=lambda h: euclidean(room, h))
        edges.append({
            "source": room["id"],
            "target": nearest_hall["id"],
            "distance": round(euclidean(room, nearest_hall), 2),
            "edge_type": "hallway",
            "accessible": True,
            "is_active": True
        })

    graph = {"nodes": nodes, "edges": edges}
    out_path = os.path.join(PROCESSED_DIR, "campus_graph.json")
    with open(out_path, "w") as f:
        json.dump(graph, f, indent=2)

    print(f"Built campus_graph.json with {len(nodes)} nodes and {len(edges)} bidirectional edges!")

if __name__ == "__main__":
    build_campus_graph()

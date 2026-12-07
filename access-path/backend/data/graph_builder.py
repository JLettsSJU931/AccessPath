import json
import math
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = str(BASE_DIR / "processed")

INFRASTRUCTURE_NODES = [
    # --- MERION HALL ---
    {"id": "merion_f0_hall_main", "building": "Merion", "floor": 0, "label": "Basement Main Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 420.0},
    {"id": "merion_f0_elev", "building": "Merion", "floor": 0, "label": "Merion Elevator (Basement)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 330.0},
    {"id": "merion_f0_stairs_e", "building": "Merion", "floor": 0, "label": "Merion East Stairs (Basement)", "type": "stairs", "accessible": False, "canvas_x": 755.0, "canvas_y": 330.0},

    {"id": "merion_f1_entrance", "building": "Merion", "floor": 1, "label": "Merion Main Accessible Entrance", "type": "entrance", "accessible": True, "canvas_x": 345.0, "canvas_y": 435.0},
    {"id": "merion_f1_hall_nw", "building": "Merion", "floor": 1, "label": "Floor 1 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 225.0},
    {"id": "merion_f1_hall_n_jct", "building": "Merion", "floor": 1, "label": "Floor 1 North-West Junction", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 225.0},
    {"id": "merion_f1_hall_ne", "building": "Merion", "floor": 1, "label": "Floor 1 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 225.0},
    {"id": "merion_f1_hall_mid_e", "building": "Merion", "floor": 1, "label": "Floor 1 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 340.0},
    {"id": "merion_f1_hall_se", "building": "Merion", "floor": 1, "label": "Floor 1 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 755.0},
    {"id": "merion_f1_hall_s", "building": "Merion", "floor": 1, "label": "Floor 1 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 540.0, "canvas_y": 755.0},
    {"id": "merion_f1_elev", "building": "Merion", "floor": 1, "label": "Merion Elevator (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 325.0},
    {"id": "merion_f1_stairs_nw", "building": "Merion", "floor": 1, "label": "Merion NW Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 165.0, "canvas_y": 225.0},
    {"id": "merion_f1_stairs_se", "building": "Merion", "floor": 1, "label": "Merion SE Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 710.0, "canvas_y": 815.0},

    {"id": "merion_f2_hall_nw", "building": "Merion", "floor": 2, "label": "Floor 2 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 225.0},
    {"id": "merion_f2_hall_n_jct", "building": "Merion", "floor": 2, "label": "Floor 2 North-West Junction", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 225.0},
    {"id": "merion_f2_hall_w_spur", "building": "Merion", "floor": 2, "label": "Floor 2 West Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 435.0},
    {"id": "merion_f2_hall_ne", "building": "Merion", "floor": 2, "label": "Floor 2 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 225.0},
    {"id": "merion_f2_hall_mid_e", "building": "Merion", "floor": 2, "label": "Floor 2 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 340.0},
    {"id": "merion_f2_hall_se", "building": "Merion", "floor": 2, "label": "Floor 2 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 755.0},
    {"id": "merion_f2_hall_s", "building": "Merion", "floor": 2, "label": "Floor 2 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 540.0, "canvas_y": 755.0},
    {"id": "merion_f2_elev", "building": "Merion", "floor": 2, "label": "Merion Elevator (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 325.0},
    {"id": "merion_f2_stairs_nw", "building": "Merion", "floor": 2, "label": "Merion NW Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 180.0, "canvas_y": 225.0},
    {"id": "merion_f2_stairs_se", "building": "Merion", "floor": 2, "label": "Merion SE Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 710.0, "canvas_y": 815.0},

    {"id": "merion_f3_hall_nw", "building": "Merion", "floor": 3, "label": "Floor 3 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_n_jct", "building": "Merion", "floor": 3, "label": "Floor 3 North-West Junction", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_w_spur", "building": "Merion", "floor": 3, "label": "Floor 3 West Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 435.0},
    {"id": "merion_f3_hall_n", "building": "Merion", "floor": 3, "label": "Floor 3 North Corridor", "type": "hallway", "accessible": True, "canvas_x": 550.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_ne", "building": "Merion", "floor": 3, "label": "Floor 3 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_mid_e", "building": "Merion", "floor": 3, "label": "Floor 3 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 340.0},
    {"id": "merion_f3_hall_se", "building": "Merion", "floor": 3, "label": "Floor 3 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 755.0},
    {"id": "merion_f3_hall_s", "building": "Merion", "floor": 3, "label": "Floor 3 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 540.0, "canvas_y": 755.0},
    {"id": "merion_f3_elev", "building": "Merion", "floor": 3, "label": "Merion Elevator (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 325.0},
    {"id": "merion_f3_stairs_nw", "building": "Merion", "floor": 3, "label": "Merion NW Stairs (Floor 3)", "type": "stairs", "accessible": False, "canvas_x": 175.0, "canvas_y": 225.0},

    # --- MANDEVILLE HALL ---
    {"id": "mandeville_f1_hall_w", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 95.0, "canvas_y": 542.0},
    {"id": "mandeville_f1_hall_mid_w", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 West-Central Corridor", "type": "hallway", "accessible": True, "canvas_x": 435.0, "canvas_y": 542.0},
    {"id": "mandeville_f1_entrance", "building": "Mandeville", "floor": 1, "label": "Mandeville Central Lobby Entrance", "type": "entrance", "accessible": True, "canvas_x": 510.0, "canvas_y": 512.0},
    {"id": "mandeville_f1_elev", "building": "Mandeville", "floor": 1, "label": "Mandeville Central Elevators (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 512.0},
    {"id": "mandeville_f1_hall_e", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 715.0, "canvas_y": 512.0},
    {"id": "mandeville_f1_ramp", "building": "Mandeville", "floor": 1, "label": "Auditorium Accessible Ramp", "type": "ramp", "accessible": True, "canvas_x": 860.0, "canvas_y": 240.0},
    {"id": "mandeville_f1_lift", "building": "Mandeville", "floor": 1, "label": "Auditorium Stage Platform Lift", "type": "elevator", "accessible": True, "canvas_x": 945.0, "canvas_y": 350.0},

    {"id": "mandeville_f2_hall_w", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 180.0, "canvas_y": 475.0},
    {"id": "mandeville_f2_lobby", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 Central Bridge", "type": "hallway", "accessible": True, "canvas_x": 510.0, "canvas_y": 475.0},
    {"id": "mandeville_f2_elev", "building": "Mandeville", "floor": 2, "label": "Mandeville Central Elevators (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 475.0},
    {"id": "mandeville_f2_hall_e", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 855.0, "canvas_y": 475.0},

    {"id": "mandeville_f3_hall_w", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 180.0, "canvas_y": 475.0},
    {"id": "mandeville_f3_lobby", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 Central Bridge", "type": "hallway", "accessible": True, "canvas_x": 510.0, "canvas_y": 475.0},
    {"id": "mandeville_f3_elev", "building": "Mandeville", "floor": 3, "label": "Mandeville Central Elevators (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 475.0},
    {"id": "mandeville_f3_hall_e", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 855.0, "canvas_y": 475.0},

    # --- BARBELIN HALL (Courtyard Loop: North, East, South, West) ---
    {"id": "barbelin_f0_hall_w", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 310.0, "canvas_y": 325.0},
    {"id": "barbelin_f0_hall_c", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground North Central Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 325.0},
    {"id": "barbelin_f0_hall_e", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 325.0},
    {"id": "barbelin_f0_hall_sw", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 230.0, "canvas_y": 650.0},
    {"id": "barbelin_f0_hall_se", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 560.0, "canvas_y": 650.0},
    {"id": "barbelin_f0_elev", "building": "Barbelin", "floor": 0, "label": "Barbelin Elevator (Ground)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},
    {"id": "barbelin_f0_stairs", "building": "Barbelin", "floor": 0, "label": "Barbelin Main Stairs (Ground)", "type": "stairs", "accessible": False, "canvas_x": 450.0, "canvas_y": 290.0},

    {"id": "barbelin_f1_entrance", "building": "Barbelin", "floor": 1, "label": "Barbelin Main Accessible Entrance", "type": "entrance", "accessible": True, "canvas_x": 455.0, "canvas_y": 665.0},
    {"id": "barbelin_f1_hall_w", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 310.0, "canvas_y": 350.0},
    {"id": "barbelin_f1_hall_c", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 North Lobby", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f1_hall_e", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 350.0},
    {"id": "barbelin_f1_hall_sw", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 185.0, "canvas_y": 665.0},
    {"id": "barbelin_f1_hall_se", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 565.0, "canvas_y": 665.0},
    {"id": "barbelin_f1_hall_ewing", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 East Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 755.0, "canvas_y": 545.0},
    {"id": "barbelin_f1_elev", "building": "Barbelin", "floor": 1, "label": "Barbelin Elevator (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},
    {"id": "barbelin_f1_stairs", "building": "Barbelin", "floor": 1, "label": "Barbelin Main Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 450.0, "canvas_y": 290.0},

    {"id": "barbelin_f2_hall_w", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 310.0, "canvas_y": 350.0},
    {"id": "barbelin_f2_hall_c", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 North Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f2_hall_e", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 350.0},
    {"id": "barbelin_f2_hall_sw", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 185.0, "canvas_y": 665.0},
    {"id": "barbelin_f2_hall_se", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 565.0, "canvas_y": 665.0},
    {"id": "barbelin_f2_hall_ewing", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 East Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 755.0, "canvas_y": 545.0},
    {"id": "barbelin_f2_elev", "building": "Barbelin", "floor": 2, "label": "Barbelin Elevator (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},
    {"id": "barbelin_f2_stairs", "building": "Barbelin", "floor": 2, "label": "Barbelin Main Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 450.0, "canvas_y": 290.0},

    {"id": "barbelin_f3_hall_c", "building": "Barbelin", "floor": 3, "label": "Barbelin Mezzanine Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f3_elev", "building": "Barbelin", "floor": 3, "label": "Barbelin Elevator (Mezzanine)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},

    {"id": "barbelin_f4_hall_w", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 350.0, "canvas_y": 350.0},
    {"id": "barbelin_f4_hall_c", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 North Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f4_hall_e", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 350.0},
    {"id": "barbelin_f4_hall_sw", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 350.0, "canvas_y": 650.0},
    {"id": "barbelin_f4_hall_se", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 565.0, "canvas_y": 650.0},
    {"id": "barbelin_f4_elev", "building": "Barbelin", "floor": 4, "label": "Barbelin Elevator (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},

    # --- BELLARMINE HALL ---
    {"id": "bellarmine_f0_entrance", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Ground Accessible Entrance", "type": "entrance", "accessible": True, "canvas_x": 500.0, "canvas_y": 520.0},
    {"id": "bellarmine_f0_hall_w", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Ground West Corridor", "type": "hallway", "accessible": True, "canvas_x": 320.0, "canvas_y": 535.0},
    {"id": "bellarmine_f0_hall_e", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Ground East Corridor", "type": "hallway", "accessible": True, "canvas_x": 680.0, "canvas_y": 535.0},
    {"id": "bellarmine_f0_elev", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Elevator (Ground)", "type": "elevator", "accessible": True, "canvas_x": 520.0, "canvas_y": 480.0},
    {"id": "bellarmine_f0_stairs", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Stairs (Ground)", "type": "stairs", "accessible": False, "canvas_x": 480.0, "canvas_y": 480.0},

    {"id": "bellarmine_f1_hall_w", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Floor 1 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 320.0, "canvas_y": 535.0},
    {"id": "bellarmine_f1_hall_c", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Floor 1 Central Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 520.0},
    {"id": "bellarmine_f1_hall_e", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Floor 1 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 680.0, "canvas_y": 535.0},
    {"id": "bellarmine_f1_elev", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Elevator (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 520.0, "canvas_y": 480.0},
    {"id": "bellarmine_f1_stairs", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 480.0, "canvas_y": 480.0},
]

MANUAL_EDGES = [
    # Merion
    ("merion_f0_hall_main", "merion_f0_elev", "hallway", True),
    ("merion_f0_hall_main", "merion_f0_stairs_e", "stairs", False),
    ("merion_f1_entrance", "merion_f1_hall_n_jct", "hallway", True),
    ("merion_f1_hall_nw", "merion_f1_hall_n_jct", "hallway", True),
    ("merion_f1_hall_n_jct", "merion_f1_hall_ne", "hallway", True),
    ("merion_f1_hall_ne", "merion_f1_hall_mid_e", "hallway", True),
    ("merion_f1_hall_mid_e", "merion_f1_elev", "hallway", True),
    ("merion_f1_hall_mid_e", "merion_f1_hall_se", "hallway", True),
    ("merion_f1_hall_se", "merion_f1_hall_s", "hallway", True),
    ("merion_f1_hall_nw", "merion_f1_stairs_nw", "stairs", False),
    ("merion_f1_hall_se", "merion_f1_stairs_se", "stairs", False),
    ("merion_f2_hall_nw", "merion_f2_hall_n_jct", "hallway", True),
    ("merion_f2_hall_n_jct", "merion_f2_hall_w_spur", "hallway", True),
    ("merion_f2_hall_n_jct", "merion_f2_hall_ne", "hallway", True),
    ("merion_f2_hall_ne", "merion_f2_hall_mid_e", "hallway", True),
    ("merion_f2_hall_mid_e", "merion_f2_elev", "hallway", True),
    ("merion_f2_hall_mid_e", "merion_f2_hall_se", "hallway", True),
    ("merion_f2_hall_se", "merion_f2_hall_s", "hallway", True),
    ("merion_f2_hall_nw", "merion_f2_stairs_nw", "stairs", False),
    ("merion_f2_hall_se", "merion_f2_stairs_se", "stairs", False),
    ("merion_f3_hall_nw", "merion_f3_hall_n_jct", "hallway", True),
    ("merion_f3_hall_n_jct", "merion_f3_hall_w_spur", "hallway", True),
    ("merion_f3_hall_n_jct", "merion_f3_hall_n", "hallway", True),
    ("merion_f3_hall_n", "merion_f3_hall_ne", "hallway", True),
    ("merion_f3_hall_ne", "merion_f3_hall_mid_e", "hallway", True),
    ("merion_f3_hall_mid_e", "merion_f3_elev", "hallway", True),
    ("merion_f3_hall_mid_e", "merion_f3_hall_se", "hallway", True),
    ("merion_f3_hall_se", "merion_f3_hall_s", "hallway", True),
    ("merion_f3_hall_nw", "merion_f3_stairs_nw", "stairs", False),
    ("merion_f0_elev", "merion_f1_elev", "elevator", True),
    ("merion_f1_elev", "merion_f2_elev", "elevator", True),
    ("merion_f2_elev", "merion_f3_elev", "elevator", True),
    ("merion_f1_stairs_nw", "merion_f2_stairs_nw", "stairs", False),
    ("merion_f2_stairs_nw", "merion_f3_stairs_nw", "stairs", False),
    ("merion_f1_stairs_se", "merion_f2_stairs_se", "stairs", False),

    # Mandeville
    ("mandeville_f1_hall_w", "mandeville_f1_hall_mid_w", "hallway", True),
    ("mandeville_f1_hall_mid_w", "mandeville_f1_entrance", "hallway", True),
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

    # Barbelin (Courtyard Loop)
    ("barbelin_f0_hall_w", "barbelin_f0_hall_c", "hallway", True),
    ("barbelin_f0_hall_c", "barbelin_f0_hall_e", "hallway", True),
    ("barbelin_f0_hall_e", "barbelin_f0_hall_se", "hallway", True),
    ("barbelin_f0_hall_se", "barbelin_f0_hall_sw", "hallway", True),
    ("barbelin_f0_hall_sw", "barbelin_f0_hall_w", "hallway", True),
    ("barbelin_f0_hall_c", "barbelin_f0_elev", "hallway", True),
    ("barbelin_f0_hall_c", "barbelin_f0_stairs", "stairs", False),

    ("barbelin_f1_hall_w", "barbelin_f1_hall_c", "hallway", True),
    ("barbelin_f1_hall_c", "barbelin_f1_hall_e", "hallway", True),
    ("barbelin_f1_hall_e", "barbelin_f1_hall_se", "hallway", True),
    ("barbelin_f1_hall_se", "barbelin_f1_entrance", "hallway", True),
    ("barbelin_f1_entrance", "barbelin_f1_hall_sw", "hallway", True),
    ("barbelin_f1_hall_sw", "barbelin_f1_hall_w", "hallway", True),
    ("barbelin_f1_hall_se", "barbelin_f1_hall_ewing", "hallway", True),
    ("barbelin_f1_hall_c", "barbelin_f1_elev", "hallway", True),
    ("barbelin_f1_hall_c", "barbelin_f1_stairs", "stairs", False),

    ("barbelin_f2_hall_w", "barbelin_f2_hall_c", "hallway", True),
    ("barbelin_f2_hall_c", "barbelin_f2_hall_e", "hallway", True),
    ("barbelin_f2_hall_e", "barbelin_f2_hall_se", "hallway", True),
    ("barbelin_f2_hall_se", "barbelin_f2_hall_sw", "hallway", True),
    ("barbelin_f2_hall_sw", "barbelin_f2_hall_w", "hallway", True),
    ("barbelin_f2_hall_se", "barbelin_f2_hall_ewing", "hallway", True),
    ("barbelin_f2_hall_c", "barbelin_f2_elev", "hallway", True),
    ("barbelin_f2_hall_c", "barbelin_f2_stairs", "stairs", False),

    ("barbelin_f3_hall_c", "barbelin_f3_elev", "hallway", True),

    ("barbelin_f4_hall_w", "barbelin_f4_hall_c", "hallway", True),
    ("barbelin_f4_hall_c", "barbelin_f4_hall_e", "hallway", True),
    ("barbelin_f4_hall_e", "barbelin_f4_hall_se", "hallway", True),
    ("barbelin_f4_hall_se", "barbelin_f4_hall_sw", "hallway", True),
    ("barbelin_f4_hall_sw", "barbelin_f4_hall_w", "hallway", True),
    ("barbelin_f4_hall_c", "barbelin_f4_elev", "hallway", True),

    ("barbelin_f0_elev", "barbelin_f1_elev", "elevator", True),
    ("barbelin_f1_elev", "barbelin_f2_elev", "elevator", True),
    ("barbelin_f2_elev", "barbelin_f3_elev", "elevator", True),
    ("barbelin_f3_elev", "barbelin_f4_elev", "elevator", True),
    ("barbelin_f0_stairs", "barbelin_f1_stairs", "stairs", False),
    ("barbelin_f1_stairs", "barbelin_f2_stairs", "stairs", False),

    # Bellarmine
    ("bellarmine_f0_entrance", "bellarmine_f0_hall_w", "hallway", True),
    ("bellarmine_f0_entrance", "bellarmine_f0_hall_e", "hallway", True),
    ("bellarmine_f0_entrance", "bellarmine_f0_elev", "hallway", True),
    ("bellarmine_f0_entrance", "bellarmine_f0_stairs", "stairs", False),
    ("bellarmine_f1_hall_w", "bellarmine_f1_hall_c", "hallway", True),
    ("bellarmine_f1_hall_c", "bellarmine_f1_hall_e", "hallway", True),
    ("bellarmine_f1_hall_c", "bellarmine_f1_elev", "hallway", True),
    ("bellarmine_f1_hall_c", "bellarmine_f1_stairs", "stairs", False),
    ("bellarmine_f0_elev", "bellarmine_f1_elev", "elevator", True),
    ("bellarmine_f0_stairs", "bellarmine_f1_stairs", "stairs", False),

    # Outdoor Accessible Campus Pathways between Building Entrances
    ("barbelin_f1_entrance", "bellarmine_f0_entrance", "outdoor_path", True),
    ("barbelin_f1_entrance", "merion_f1_entrance", "outdoor_path", True),
    ("merion_f1_entrance", "mandeville_f1_entrance", "outdoor_path", True),
    ("bellarmine_f0_entrance", "merion_f1_entrance", "outdoor_path", True),
]


def euclidean(n1: dict, n2: dict) -> float:
    return math.hypot(n1["canvas_x"] - n2["canvas_x"], n1["canvas_y"] - n2["canvas_y"])


def build_campus_graph():
    nodes = list(INFRASTRUCTURE_NODES)
    for bldg_file in ["merion_nodes.json", "mandeville_nodes.json", "barbelin_nodes.json", "bellarmine_nodes.json"]:
        path = os.path.join(PROCESSED_DIR, bldg_file)
        if os.path.exists(path):
            with open(path) as f:
                nodes.extend(json.load(f))

    node_map = {n["id"]: n for n in nodes}
    edges = []

    for src, dst, edge_type, accessible in MANUAL_EDGES:
        if src in node_map and dst in node_map:
            if edge_type in ("elevator", "stairs"):
                dist = 35.0
            elif edge_type == "outdoor_path":
                dist = 180.0
            else:
                dist = round(euclidean(node_map[src], node_map[dst]), 2)
            edges.append({
                "source": src,
                "target": dst,
                "distance": dist,
                "edge_type": edge_type,
                "accessible": accessible,
                "is_active": True
            })

    # Subdivide hallway segments into spine waypoints every ~25 units
    subdivided_edges = []
    waypoint_idx = 0
    for edge in edges:
        src_n = node_map[edge["source"]]
        dst_n = node_map[edge["target"]]
        if (
            edge["edge_type"] == "hallway"
            and src_n["building"] == dst_n["building"]
            and src_n["floor"] == dst_n["floor"]
            and edge["distance"] > 35.0
        ):
            steps = max(2, int(round(edge["distance"] / 25.0)))
            chain = [src_n["id"]]
            for s in range(1, steps):
                t = s / steps
                waypoint_idx += 1
                wp_id = f"{src_n['building'].lower()}_f{src_n['floor']}_wp_{waypoint_idx}"
                wp_node = {
                    "id": wp_id,
                    "building": src_n["building"],
                    "floor": src_n["floor"],
                    "label": f"{src_n['building']} Floor {src_n['floor']} Corridor",
                    "type": "hallway",
                    "accessible": True,
                    "canvas_x": round(src_n["canvas_x"] + t * (dst_n["canvas_x"] - src_n["canvas_x"]), 1),
                    "canvas_y": round(src_n["canvas_y"] + t * (dst_n["canvas_y"] - src_n["canvas_y"]), 1),
                }
                nodes.append(wp_node)
                node_map[wp_id] = wp_node
                chain.append(wp_id)
            chain.append(dst_n["id"])
            for a, b in zip(chain, chain[1:]):
                subdivided_edges.append({
                    "source": a,
                    "target": b,
                    "distance": round(euclidean(node_map[a], node_map[b]), 2),
                    "edge_type": "hallway",
                    "accessible": edge["accessible"],
                    "is_active": True,
                })
        else:
            subdivided_edges.append(edge)
    edges = subdivided_edges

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

    print(f"Built campus_graph.json with {len(nodes)} nodes and {len(edges)} bidirectional edges across all 4 buildings!")


if __name__ == "__main__":
    build_campus_graph()
EOFcat <<'EOF' > ~/AccessPath/access-path/backend/data/graph_builder.py
import json
import math
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = str(BASE_DIR / "processed")

INFRASTRUCTURE_NODES = [
    # --- MERION HALL ---
    {"id": "merion_f0_hall_main", "building": "Merion", "floor": 0, "label": "Basement Main Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 420.0},
    {"id": "merion_f0_elev", "building": "Merion", "floor": 0, "label": "Merion Elevator (Basement)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 330.0},
    {"id": "merion_f0_stairs_e", "building": "Merion", "floor": 0, "label": "Merion East Stairs (Basement)", "type": "stairs", "accessible": False, "canvas_x": 755.0, "canvas_y": 330.0},

    {"id": "merion_f1_entrance", "building": "Merion", "floor": 1, "label": "Merion Main Accessible Entrance", "type": "entrance", "accessible": True, "canvas_x": 345.0, "canvas_y": 435.0},
    {"id": "merion_f1_hall_nw", "building": "Merion", "floor": 1, "label": "Floor 1 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 225.0},
    {"id": "merion_f1_hall_n_jct", "building": "Merion", "floor": 1, "label": "Floor 1 North-West Junction", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 225.0},
    {"id": "merion_f1_hall_ne", "building": "Merion", "floor": 1, "label": "Floor 1 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 225.0},
    {"id": "merion_f1_hall_mid_e", "building": "Merion", "floor": 1, "label": "Floor 1 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 340.0},
    {"id": "merion_f1_hall_se", "building": "Merion", "floor": 1, "label": "Floor 1 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 755.0},
    {"id": "merion_f1_hall_s", "building": "Merion", "floor": 1, "label": "Floor 1 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 540.0, "canvas_y": 755.0},
    {"id": "merion_f1_elev", "building": "Merion", "floor": 1, "label": "Merion Elevator (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 325.0},
    {"id": "merion_f1_stairs_nw", "building": "Merion", "floor": 1, "label": "Merion NW Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 165.0, "canvas_y": 225.0},
    {"id": "merion_f1_stairs_se", "building": "Merion", "floor": 1, "label": "Merion SE Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 710.0, "canvas_y": 815.0},

    {"id": "merion_f2_hall_nw", "building": "Merion", "floor": 2, "label": "Floor 2 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 225.0},
    {"id": "merion_f2_hall_n_jct", "building": "Merion", "floor": 2, "label": "Floor 2 North-West Junction", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 225.0},
    {"id": "merion_f2_hall_w_spur", "building": "Merion", "floor": 2, "label": "Floor 2 West Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 435.0},
    {"id": "merion_f2_hall_ne", "building": "Merion", "floor": 2, "label": "Floor 2 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 225.0},
    {"id": "merion_f2_hall_mid_e", "building": "Merion", "floor": 2, "label": "Floor 2 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 340.0},
    {"id": "merion_f2_hall_se", "building": "Merion", "floor": 2, "label": "Floor 2 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 755.0},
    {"id": "merion_f2_hall_s", "building": "Merion", "floor": 2, "label": "Floor 2 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 540.0, "canvas_y": 755.0},
    {"id": "merion_f2_elev", "building": "Merion", "floor": 2, "label": "Merion Elevator (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 325.0},
    {"id": "merion_f2_stairs_nw", "building": "Merion", "floor": 2, "label": "Merion NW Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 180.0, "canvas_y": 225.0},
    {"id": "merion_f2_stairs_se", "building": "Merion", "floor": 2, "label": "Merion SE Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 710.0, "canvas_y": 815.0},

    {"id": "merion_f3_hall_nw", "building": "Merion", "floor": 3, "label": "Floor 3 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 220.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_n_jct", "building": "Merion", "floor": 3, "label": "Floor 3 North-West Junction", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_w_spur", "building": "Merion", "floor": 3, "label": "Floor 3 West Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 345.0, "canvas_y": 435.0},
    {"id": "merion_f3_hall_n", "building": "Merion", "floor": 3, "label": "Floor 3 North Corridor", "type": "hallway", "accessible": True, "canvas_x": 550.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_ne", "building": "Merion", "floor": 3, "label": "Floor 3 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 225.0},
    {"id": "merion_f3_hall_mid_e", "building": "Merion", "floor": 3, "label": "Floor 3 Elevator Lobby", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 340.0},
    {"id": "merion_f3_hall_se", "building": "Merion", "floor": 3, "label": "Floor 3 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 710.0, "canvas_y": 755.0},
    {"id": "merion_f3_hall_s", "building": "Merion", "floor": 3, "label": "Floor 3 South Corridor", "type": "hallway", "accessible": True, "canvas_x": 540.0, "canvas_y": 755.0},
    {"id": "merion_f3_elev", "building": "Merion", "floor": 3, "label": "Merion Elevator (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 710.0, "canvas_y": 325.0},
    {"id": "merion_f3_stairs_nw", "building": "Merion", "floor": 3, "label": "Merion NW Stairs (Floor 3)", "type": "stairs", "accessible": False, "canvas_x": 175.0, "canvas_y": 225.0},

    # --- MANDEVILLE HALL ---
    {"id": "mandeville_f1_hall_w", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 95.0, "canvas_y": 542.0},
    {"id": "mandeville_f1_hall_mid_w", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 West-Central Corridor", "type": "hallway", "accessible": True, "canvas_x": 435.0, "canvas_y": 542.0},
    {"id": "mandeville_f1_entrance", "building": "Mandeville", "floor": 1, "label": "Mandeville Central Lobby Entrance", "type": "entrance", "accessible": True, "canvas_x": 510.0, "canvas_y": 512.0},
    {"id": "mandeville_f1_elev", "building": "Mandeville", "floor": 1, "label": "Mandeville Central Elevators (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 512.0},
    {"id": "mandeville_f1_hall_e", "building": "Mandeville", "floor": 1, "label": "Mandeville Floor 1 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 715.0, "canvas_y": 512.0},
    {"id": "mandeville_f1_ramp", "building": "Mandeville", "floor": 1, "label": "Auditorium Accessible Ramp", "type": "ramp", "accessible": True, "canvas_x": 860.0, "canvas_y": 240.0},
    {"id": "mandeville_f1_lift", "building": "Mandeville", "floor": 1, "label": "Auditorium Stage Platform Lift", "type": "elevator", "accessible": True, "canvas_x": 945.0, "canvas_y": 350.0},

    {"id": "mandeville_f2_hall_w", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 180.0, "canvas_y": 475.0},
    {"id": "mandeville_f2_lobby", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 Central Bridge", "type": "hallway", "accessible": True, "canvas_x": 510.0, "canvas_y": 475.0},
    {"id": "mandeville_f2_elev", "building": "Mandeville", "floor": 2, "label": "Mandeville Central Elevators (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 475.0},
    {"id": "mandeville_f2_hall_e", "building": "Mandeville", "floor": 2, "label": "Mandeville Floor 2 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 855.0, "canvas_y": 475.0},

    {"id": "mandeville_f3_hall_w", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 180.0, "canvas_y": 475.0},
    {"id": "mandeville_f3_lobby", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 Central Bridge", "type": "hallway", "accessible": True, "canvas_x": 510.0, "canvas_y": 475.0},
    {"id": "mandeville_f3_elev", "building": "Mandeville", "floor": 3, "label": "Mandeville Central Elevators (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 595.0, "canvas_y": 475.0},
    {"id": "mandeville_f3_hall_e", "building": "Mandeville", "floor": 3, "label": "Mandeville Floor 3 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 855.0, "canvas_y": 475.0},

    # --- BARBELIN HALL (Courtyard Loop: North, East, South, West) ---
    {"id": "barbelin_f0_hall_w", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 310.0, "canvas_y": 325.0},
    {"id": "barbelin_f0_hall_c", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground North Central Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 325.0},
    {"id": "barbelin_f0_hall_e", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 325.0},
    {"id": "barbelin_f0_hall_sw", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 230.0, "canvas_y": 650.0},
    {"id": "barbelin_f0_hall_se", "building": "Barbelin", "floor": 0, "label": "Barbelin Ground SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 560.0, "canvas_y": 650.0},
    {"id": "barbelin_f0_elev", "building": "Barbelin", "floor": 0, "label": "Barbelin Elevator (Ground)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},
    {"id": "barbelin_f0_stairs", "building": "Barbelin", "floor": 0, "label": "Barbelin Main Stairs (Ground)", "type": "stairs", "accessible": False, "canvas_x": 450.0, "canvas_y": 290.0},

    {"id": "barbelin_f1_entrance", "building": "Barbelin", "floor": 1, "label": "Barbelin Main Accessible Entrance", "type": "entrance", "accessible": True, "canvas_x": 455.0, "canvas_y": 665.0},
    {"id": "barbelin_f1_hall_w", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 310.0, "canvas_y": 350.0},
    {"id": "barbelin_f1_hall_c", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 North Lobby", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f1_hall_e", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 350.0},
    {"id": "barbelin_f1_hall_sw", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 185.0, "canvas_y": 665.0},
    {"id": "barbelin_f1_hall_se", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 565.0, "canvas_y": 665.0},
    {"id": "barbelin_f1_hall_ewing", "building": "Barbelin", "floor": 1, "label": "Barbelin Floor 1 East Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 755.0, "canvas_y": 545.0},
    {"id": "barbelin_f1_elev", "building": "Barbelin", "floor": 1, "label": "Barbelin Elevator (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},
    {"id": "barbelin_f1_stairs", "building": "Barbelin", "floor": 1, "label": "Barbelin Main Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 450.0, "canvas_y": 290.0},

    {"id": "barbelin_f2_hall_w", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 310.0, "canvas_y": 350.0},
    {"id": "barbelin_f2_hall_c", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 North Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f2_hall_e", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 350.0},
    {"id": "barbelin_f2_hall_sw", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 185.0, "canvas_y": 665.0},
    {"id": "barbelin_f2_hall_se", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 565.0, "canvas_y": 665.0},
    {"id": "barbelin_f2_hall_ewing", "building": "Barbelin", "floor": 2, "label": "Barbelin Floor 2 East Wing Corridor", "type": "hallway", "accessible": True, "canvas_x": 755.0, "canvas_y": 545.0},
    {"id": "barbelin_f2_elev", "building": "Barbelin", "floor": 2, "label": "Barbelin Elevator (Floor 2)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},
    {"id": "barbelin_f2_stairs", "building": "Barbelin", "floor": 2, "label": "Barbelin Main Stairs (Floor 2)", "type": "stairs", "accessible": False, "canvas_x": 450.0, "canvas_y": 290.0},

    {"id": "barbelin_f3_hall_c", "building": "Barbelin", "floor": 3, "label": "Barbelin Mezzanine Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f3_elev", "building": "Barbelin", "floor": 3, "label": "Barbelin Elevator (Mezzanine)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},

    {"id": "barbelin_f4_hall_w", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 NW Corridor", "type": "hallway", "accessible": True, "canvas_x": 350.0, "canvas_y": 350.0},
    {"id": "barbelin_f4_hall_c", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 North Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 350.0},
    {"id": "barbelin_f4_hall_e", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 NE Corridor", "type": "hallway", "accessible": True, "canvas_x": 620.0, "canvas_y": 350.0},
    {"id": "barbelin_f4_hall_sw", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 SW Corridor", "type": "hallway", "accessible": True, "canvas_x": 350.0, "canvas_y": 650.0},
    {"id": "barbelin_f4_hall_se", "building": "Barbelin", "floor": 4, "label": "Barbelin Floor 3 SE Corridor", "type": "hallway", "accessible": True, "canvas_x": 565.0, "canvas_y": 650.0},
    {"id": "barbelin_f4_elev", "building": "Barbelin", "floor": 4, "label": "Barbelin Elevator (Floor 3)", "type": "elevator", "accessible": True, "canvas_x": 500.0, "canvas_y": 290.0},

    # --- BELLARMINE HALL ---
    {"id": "bellarmine_f0_entrance", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Ground Accessible Entrance", "type": "entrance", "accessible": True, "canvas_x": 500.0, "canvas_y": 520.0},
    {"id": "bellarmine_f0_hall_w", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Ground West Corridor", "type": "hallway", "accessible": True, "canvas_x": 320.0, "canvas_y": 535.0},
    {"id": "bellarmine_f0_hall_e", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Ground East Corridor", "type": "hallway", "accessible": True, "canvas_x": 680.0, "canvas_y": 535.0},
    {"id": "bellarmine_f0_elev", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Elevator (Ground)", "type": "elevator", "accessible": True, "canvas_x": 520.0, "canvas_y": 480.0},
    {"id": "bellarmine_f0_stairs", "building": "Bellarmine", "floor": 0, "label": "Bellarmine Stairs (Ground)", "type": "stairs", "accessible": False, "canvas_x": 480.0, "canvas_y": 480.0},

    {"id": "bellarmine_f1_hall_w", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Floor 1 West Corridor", "type": "hallway", "accessible": True, "canvas_x": 320.0, "canvas_y": 535.0},
    {"id": "bellarmine_f1_hall_c", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Floor 1 Central Corridor", "type": "hallway", "accessible": True, "canvas_x": 500.0, "canvas_y": 520.0},
    {"id": "bellarmine_f1_hall_e", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Floor 1 East Corridor", "type": "hallway", "accessible": True, "canvas_x": 680.0, "canvas_y": 535.0},
    {"id": "bellarmine_f1_elev", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Elevator (Floor 1)", "type": "elevator", "accessible": True, "canvas_x": 520.0, "canvas_y": 480.0},
    {"id": "bellarmine_f1_stairs", "building": "Bellarmine", "floor": 1, "label": "Bellarmine Stairs (Floor 1)", "type": "stairs", "accessible": False, "canvas_x": 480.0, "canvas_y": 480.0},
]

MANUAL_EDGES = [
    # Merion
    ("merion_f0_hall_main", "merion_f0_elev", "hallway", True),
    ("merion_f0_hall_main", "merion_f0_stairs_e", "stairs", False),
    ("merion_f1_entrance", "merion_f1_hall_n_jct", "hallway", True),
    ("merion_f1_hall_nw", "merion_f1_hall_n_jct", "hallway", True),
    ("merion_f1_hall_n_jct", "merion_f1_hall_ne", "hallway", True),
    ("merion_f1_hall_ne", "merion_f1_hall_mid_e", "hallway", True),
    ("merion_f1_hall_mid_e", "merion_f1_elev", "hallway", True),
    ("merion_f1_hall_mid_e", "merion_f1_hall_se", "hallway", True),
    ("merion_f1_hall_se", "merion_f1_hall_s", "hallway", True),
    ("merion_f1_hall_nw", "merion_f1_stairs_nw", "stairs", False),
    ("merion_f1_hall_se", "merion_f1_stairs_se", "stairs", False),
    ("merion_f2_hall_nw", "merion_f2_hall_n_jct", "hallway", True),
    ("merion_f2_hall_n_jct", "merion_f2_hall_w_spur", "hallway", True),
    ("merion_f2_hall_n_jct", "merion_f2_hall_ne", "hallway", True),
    ("merion_f2_hall_ne", "merion_f2_hall_mid_e", "hallway", True),
    ("merion_f2_hall_mid_e", "merion_f2_elev", "hallway", True),
    ("merion_f2_hall_mid_e", "merion_f2_hall_se", "hallway", True),
    ("merion_f2_hall_se", "merion_f2_hall_s", "hallway", True),
    ("merion_f2_hall_nw", "merion_f2_stairs_nw", "stairs", False),
    ("merion_f2_hall_se", "merion_f2_stairs_se", "stairs", False),
    ("merion_f3_hall_nw", "merion_f3_hall_n_jct", "hallway", True),
    ("merion_f3_hall_n_jct", "merion_f3_hall_w_spur", "hallway", True),
    ("merion_f3_hall_n_jct", "merion_f3_hall_n", "hallway", True),
    ("merion_f3_hall_n", "merion_f3_hall_ne", "hallway", True),
    ("merion_f3_hall_ne", "merion_f3_hall_mid_e", "hallway", True),
    ("merion_f3_hall_mid_e", "merion_f3_elev", "hallway", True),
    ("merion_f3_hall_mid_e", "merion_f3_hall_se", "hallway", True),
    ("merion_f3_hall_se", "merion_f3_hall_s", "hallway", True),
    ("merion_f3_hall_nw", "merion_f3_stairs_nw", "stairs", False),
    ("merion_f0_elev", "merion_f1_elev", "elevator", True),
    ("merion_f1_elev", "merion_f2_elev", "elevator", True),
    ("merion_f2_elev", "merion_f3_elev", "elevator", True),
    ("merion_f1_stairs_nw", "merion_f2_stairs_nw", "stairs", False),
    ("merion_f2_stairs_nw", "merion_f3_stairs_nw", "stairs", False),
    ("merion_f1_stairs_se", "merion_f2_stairs_se", "stairs", False),

    # Mandeville
    ("mandeville_f1_hall_w", "mandeville_f1_hall_mid_w", "hallway", True),
    ("mandeville_f1_hall_mid_w", "mandeville_f1_entrance", "hallway", True),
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

    # Barbelin (Courtyard Loop)
    ("barbelin_f0_hall_w", "barbelin_f0_hall_c", "hallway", True),
    ("barbelin_f0_hall_c", "barbelin_f0_hall_e", "hallway", True),
    ("barbelin_f0_hall_e", "barbelin_f0_hall_se", "hallway", True),
    ("barbelin_f0_hall_se", "barbelin_f0_hall_sw", "hallway", True),
    ("barbelin_f0_hall_sw", "barbelin_f0_hall_w", "hallway", True),
    ("barbelin_f0_hall_c", "barbelin_f0_elev", "hallway", True),
    ("barbelin_f0_hall_c", "barbelin_f0_stairs", "stairs", False),

    ("barbelin_f1_hall_w", "barbelin_f1_hall_c", "hallway", True),
    ("barbelin_f1_hall_c", "barbelin_f1_hall_e", "hallway", True),
    ("barbelin_f1_hall_e", "barbelin_f1_hall_se", "hallway", True),
    ("barbelin_f1_hall_se", "barbelin_f1_entrance", "hallway", True),
    ("barbelin_f1_entrance", "barbelin_f1_hall_sw", "hallway", True),
    ("barbelin_f1_hall_sw", "barbelin_f1_hall_w", "hallway", True),
    ("barbelin_f1_hall_se", "barbelin_f1_hall_ewing", "hallway", True),
    ("barbelin_f1_hall_c", "barbelin_f1_elev", "hallway", True),
    ("barbelin_f1_hall_c", "barbelin_f1_stairs", "stairs", False),

    ("barbelin_f2_hall_w", "barbelin_f2_hall_c", "hallway", True),
    ("barbelin_f2_hall_c", "barbelin_f2_hall_e", "hallway", True),
    ("barbelin_f2_hall_e", "barbelin_f2_hall_se", "hallway", True),
    ("barbelin_f2_hall_se", "barbelin_f2_hall_sw", "hallway", True),
    ("barbelin_f2_hall_sw", "barbelin_f2_hall_w", "hallway", True),
    ("barbelin_f2_hall_se", "barbelin_f2_hall_ewing", "hallway", True),
    ("barbelin_f2_hall_c", "barbelin_f2_elev", "hallway", True),
    ("barbelin_f2_hall_c", "barbelin_f2_stairs", "stairs", False),

    ("barbelin_f3_hall_c", "barbelin_f3_elev", "hallway", True),

    ("barbelin_f4_hall_w", "barbelin_f4_hall_c", "hallway", True),
    ("barbelin_f4_hall_c", "barbelin_f4_hall_e", "hallway", True),
    ("barbelin_f4_hall_e", "barbelin_f4_hall_se", "hallway", True),
    ("barbelin_f4_hall_se", "barbelin_f4_hall_sw", "hallway", True),
    ("barbelin_f4_hall_sw", "barbelin_f4_hall_w", "hallway", True),
    ("barbelin_f4_hall_c", "barbelin_f4_elev", "hallway", True),

    ("barbelin_f0_elev", "barbelin_f1_elev", "elevator", True),
    ("barbelin_f1_elev", "barbelin_f2_elev", "elevator", True),
    ("barbelin_f2_elev", "barbelin_f3_elev", "elevator", True),
    ("barbelin_f3_elev", "barbelin_f4_elev", "elevator", True),
    ("barbelin_f0_stairs", "barbelin_f1_stairs", "stairs", False),
    ("barbelin_f1_stairs", "barbelin_f2_stairs", "stairs", False),

    # Bellarmine
    ("bellarmine_f0_entrance", "bellarmine_f0_hall_w", "hallway", True),
    ("bellarmine_f0_entrance", "bellarmine_f0_hall_e", "hallway", True),
    ("bellarmine_f0_entrance", "bellarmine_f0_elev", "hallway", True),
    ("bellarmine_f0_entrance", "bellarmine_f0_stairs", "stairs", False),
    ("bellarmine_f1_hall_w", "bellarmine_f1_hall_c", "hallway", True),
    ("bellarmine_f1_hall_c", "bellarmine_f1_hall_e", "hallway", True),
    ("bellarmine_f1_hall_c", "bellarmine_f1_elev", "hallway", True),
    ("bellarmine_f1_hall_c", "bellarmine_f1_stairs", "stairs", False),
    ("bellarmine_f0_elev", "bellarmine_f1_elev", "elevator", True),
    ("bellarmine_f0_stairs", "bellarmine_f1_stairs", "stairs", False),

    # Outdoor Accessible Campus Pathways between Building Entrances
    ("barbelin_f1_entrance", "bellarmine_f0_entrance", "outdoor_path", True),
    ("barbelin_f1_entrance", "merion_f1_entrance", "outdoor_path", True),
    ("merion_f1_entrance", "mandeville_f1_entrance", "outdoor_path", True),
    ("bellarmine_f0_entrance", "merion_f1_entrance", "outdoor_path", True),
]


def euclidean(n1: dict, n2: dict) -> float:
    return math.hypot(n1["canvas_x"] - n2["canvas_x"], n1["canvas_y"] - n2["canvas_y"])


def build_campus_graph():
    nodes = list(INFRASTRUCTURE_NODES)
    for bldg_file in ["merion_nodes.json", "mandeville_nodes.json", "barbelin_nodes.json", "bellarmine_nodes.json"]:
        path = os.path.join(PROCESSED_DIR, bldg_file)
        if os.path.exists(path):
            with open(path) as f:
                nodes.extend(json.load(f))

    node_map = {n["id"]: n for n in nodes}
    edges = []

    for src, dst, edge_type, accessible in MANUAL_EDGES:
        if src in node_map and dst in node_map:
            if edge_type in ("elevator", "stairs"):
                dist = 35.0
            elif edge_type == "outdoor_path":
                dist = 180.0
            else:
                dist = round(euclidean(node_map[src], node_map[dst]), 2)
            edges.append({
                "source": src,
                "target": dst,
                "distance": dist,
                "edge_type": edge_type,
                "accessible": accessible,
                "is_active": True
            })

    # Subdivide hallway segments into spine waypoints every ~25 units
    subdivided_edges = []
    waypoint_idx = 0
    for edge in edges:
        src_n = node_map[edge["source"]]
        dst_n = node_map[edge["target"]]
        if (
            edge["edge_type"] == "hallway"
            and src_n["building"] == dst_n["building"]
            and src_n["floor"] == dst_n["floor"]
            and edge["distance"] > 35.0
        ):
            steps = max(2, int(round(edge["distance"] / 25.0)))
            chain = [src_n["id"]]
            for s in range(1, steps):
                t = s / steps
                waypoint_idx += 1
                wp_id = f"{src_n['building'].lower()}_f{src_n['floor']}_wp_{waypoint_idx}"
                wp_node = {
                    "id": wp_id,
                    "building": src_n["building"],
                    "floor": src_n["floor"],
                    "label": f"{src_n['building']} Floor {src_n['floor']} Corridor",
                    "type": "hallway",
                    "accessible": True,
                    "canvas_x": round(src_n["canvas_x"] + t * (dst_n["canvas_x"] - src_n["canvas_x"]), 1),
                    "canvas_y": round(src_n["canvas_y"] + t * (dst_n["canvas_y"] - src_n["canvas_y"]), 1),
                }
                nodes.append(wp_node)
                node_map[wp_id] = wp_node
                chain.append(wp_id)
            chain.append(dst_n["id"])
            for a, b in zip(chain, chain[1:]):
                subdivided_edges.append({
                    "source": a,
                    "target": b,
                    "distance": round(euclidean(node_map[a], node_map[b]), 2),
                    "edge_type": "hallway",
                    "accessible": edge["accessible"],
                    "is_active": True,
                })
        else:
            subdivided_edges.append(edge)
    edges = subdivided_edges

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

    print(f"Built campus_graph.json with {len(nodes)} nodes and {len(edges)} bidirectional edges across all 4 buildings!")


if __name__ == "__main__":
    build_campus_graph()

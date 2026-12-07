-- AccessPath database schema (PostgreSQL + PostGIS)
--
-- Mirrors backend/data/processed/campus_graph.json so the routing module can
-- load its graph from here instead of the JSON file.
--
-- Docker runs this automatically the FIRST time the database volume is created
-- (see docker-compose.yml). To re-run it, reset the volume:
--     docker compose down -v && docker compose up -d --build

CREATE EXTENSION IF NOT EXISTS postgis;

-- ---------- lookup types ----------

CREATE TYPE node_type AS ENUM ('room', 'hallway', 'elevator', 'stairs', 'entrance', 'ramp');
CREATE TYPE edge_type AS ENUM ('hallway', 'stairs', 'elevator', 'ramp', 'outdoor_path');

-- ---------- buildings and floors ----------

CREATE TABLE buildings (
    name        text PRIMARY KEY,                 -- "Merion", "Barbelin", ...
    footprint   geometry(MultiPolygon, 4326)      -- real-world outline (optional, for a campus map)
);

CREATE TABLE floors (
    building    text     NOT NULL REFERENCES buildings(name) ON DELETE CASCADE,
    floor       smallint NOT NULL,                -- internal number used in node ids (f0, f1, ...)
    label       text     NOT NULL,                -- what people call it ("Ground", "Mezzanine")
    plan_image  text,                             -- PNG in backend/data/processed/ for the frontend
    PRIMARY KEY (building, floor)
);

-- ---------- graph ----------

CREATE TABLE nodes (
    id          text     PRIMARY KEY,             -- e.g. "merion_f1_entrance"
    building    text     NOT NULL,
    floor       smallint NOT NULL,
    label       text     NOT NULL,
    type        node_type NOT NULL,
    accessible  boolean  NOT NULL DEFAULT true,   -- false = stairwell, never used in accessible mode
    is_active   boolean  NOT NULL DEFAULT true,   -- false = closed (elevator out of service, ...)
    canvas_x    double precision NOT NULL,        -- position on the floor plan, 0-1000 per building
    canvas_y    double precision NOT NULL,
    -- Same position as a PostGIS point (SRID 0 = local floor-plan frame, not lat/lon).
    plan_geom   geometry(Point, 0)
                GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(canvas_x, canvas_y), 0)) STORED,
    -- Real-world position (lat/lon). Optional: fill in for entrances to put them on a campus map.
    location    geography(Point, 4326),
    FOREIGN KEY (building, floor) REFERENCES floors(building, floor) ON DELETE CASCADE
);

CREATE TABLE edges (
    id          serial   PRIMARY KEY,
    source      text     NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    target      text     NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    distance    double precision NOT NULL CHECK (distance >= 0),
    edge_type   edge_type NOT NULL,
    accessible  boolean  NOT NULL DEFAULT true,   -- false = stairs
    is_active   boolean  NOT NULL DEFAULT true,   -- false = closed (hallway under construction, ...)
    CHECK (source <> target)
);

-- Edges are undirected: (a, b) and (b, a) are the same edge, so only allow one.
CREATE UNIQUE INDEX edges_pair_uq ON edges (LEAST(source, target), GREATEST(source, target));
CREATE INDEX edges_source_idx ON edges (source);
CREATE INDEX edges_target_idx ON edges (target);
CREATE INDEX nodes_building_floor_idx ON nodes (building, floor);
CREATE INDEX nodes_plan_geom_idx ON nodes USING gist (plan_geom);
CREATE INDEX nodes_location_idx ON nodes USING gist (location);

-- ---------- handy views ----------

-- Each same-floor edge as a line on its floor plan, ready for the frontend to draw.
CREATE VIEW edge_lines AS
SELECT e.id, e.source, e.target, e.edge_type, e.accessible, e.is_active,
       a.building, a.floor,
       ST_MakeLine(a.plan_geom, b.plan_geom) AS geom
FROM edges e
JOIN nodes a ON a.id = e.source
JOIN nodes b ON b.id = e.target
WHERE a.building = b.building AND a.floor = b.floor;

-- Everything currently closed, for an admin page or a demo.
CREATE VIEW closures AS
SELECT 'node' AS kind, id AS what, label AS description FROM nodes WHERE NOT is_active
UNION ALL
SELECT 'edge', source || ' <-> ' || target, edge_type::text FROM edges WHERE NOT is_active;

------------- hazard detection ----------

-- Create the hazards table (stores live student reports of broken elevators or blocked paths)
CREATE TABLE hazards (
    id               serial   PRIMARY KEY, -- increment id for each hazard report
    building         text     NOT NULL,    -- building where hazard reported
    floor            smallint NOT NULL,    -- floor number where hazard reported
    hazard_type      text     NOT NULL,    -- hazard type (broken_elevator, blocked_entrance, construction)
    description      text,                 -- optional note written by student
    canvas_x         double precision NOT NULL, -- X coordinate on floor
    canvas_y         double precision NOT NULL, -- Y coordinate on floor
    plan_geom        geometry(Point, 0) -- convert coordinates into PostGIS point
                     GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(canvas_x, canvas_y), 0)) STORED,
    affected_node_id text     REFERENCES nodes(id) ON DELETE SET NULL, -- Stores the ID of the closest node that got disabled by this hazard
    status           text     NOT NULL DEFAULT 'active',  -- hazard status
    created_at       timestamp DEFAULT CURRENT_TIMESTAMP, -- date and time hazard was reported
    resolved_at      timestamp,                           -- date and time hazard was resolved  
    FOREIGN KEY (building, floor) REFERENCES floors(building, floor) ON DELETE CASCADE -- check if hazard's building and floor exist in the floors table
);

CREATE INDEX hazards_status_idx ON hazards (status, building, floor); -- speeds up querying active hazards on a specific building and floor
CREATE INDEX hazards_geom_idx ON hazards USING gist (plan_geom);      -- speeds up finding the closest node or elevator to a hazard report

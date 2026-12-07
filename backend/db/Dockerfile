# PostGIS with the AccessPath schema baked in. The official entrypoint runs
# everything in /docker-entrypoint-initdb.d the first time the data volume is created.
# (Copying instead of bind-mounting avoids Docker Desktop file-sharing errors on macOS.)
FROM --platform=linux/amd64 postgis/postgis:16-3.4
COPY schema.sql /docker-entrypoint-initdb.d/01_schema.sql

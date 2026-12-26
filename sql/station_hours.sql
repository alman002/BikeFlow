-- Inputs: trips (CSV with all columns VARCHAR), cfg (TIMESTAMP month_start, month_end).
-- Use start fields only; a missing end station does not invalidate a departure.
CREATE TEMP TABLE parsed AS
SELECT trim(ride_id) AS ride_id, trim(start_station_id) AS station,
  trim(start_station_name) AS name, try_cast(started_at AS TIMESTAMP) AS started,
  try_cast(start_lat AS DOUBLE) AS lat, try_cast(start_lng AS DOUBLE) AS lon
FROM trips;
CREATE TEMP TABLE valid AS
SELECT ride_id,station,name,started,lat,lon FROM parsed,cfg
WHERE ride_id IS NOT NULL AND ride_id<>'' AND regexp_full_match(station,'(JC|HB)[0-9]+')
  AND started>=month_start AND started<month_end
QUALIFY row_number() OVER (PARTITION BY ride_id ORDER BY started,station,name,lat,lon)=1;
CREATE TEMP VIEW hour_grid AS
WITH stations AS (SELECT DISTINCT station FROM valid),
hours AS (SELECT unnest(generate_series(month_start,month_end-INTERVAL '1 hour',INTERVAL '1 hour')) AS ts FROM cfg),
counts AS (SELECT station,date_trunc('hour',started) AS ts,count(*) AS n FROM valid GROUP BY ALL)
SELECT stations.station,hours.ts,coalesce(counts.n,0)::INTEGER AS y
FROM stations CROSS JOIN hours LEFT JOIN counts USING(station,ts) ORDER BY station,ts;

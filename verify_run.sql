-- ─────────────────────────────────────────────────────────
-- Phase 4 — verify the most recent run
-- Run in MySQL Workbench after your 3-cycle test.
-- ─────────────────────────────────────────────────────────

USE traffic_signal;

-- Always checks the latest run, so older runs don't interfere
SET @rid = (SELECT MAX(run_id) FROM simulation_runs);

-- ── Check 1: row counts (expect 1, 3, 12 for a 3-cycle run) ─
SELECT
    (SELECT COUNT(*) FROM simulation_runs WHERE run_id = @rid)  AS runs,
    (SELECT COUNT(*) FROM cycles          WHERE run_id = @rid)  AS cycles,
    (SELECT COUNT(*)
       FROM queue_snapshots s
       JOIN cycles c ON c.cycle_id = s.cycle_id
      WHERE c.run_id = @rid)                                    AS snapshots;

-- ── Check 2: the "SIMULATION n" lines, as stored ────────────
SELECT cycle_number, green_direction, green_duration, cars_cleared
  FROM cycles
 WHERE run_id = @rid
 ORDER BY cycle_number;

-- ── Check 3: full queue detail for every cycle ──────────────
SELECT c.cycle_number, s.direction,
       s.cars_before, s.cars_after, s.growth_rate, s.wait_seconds
  FROM queue_snapshots s
  JOIN cycles c ON c.cycle_id = s.cycle_id
 WHERE c.run_id = @rid
 ORDER BY c.cycle_number,
          FIELD(s.direction, 'north', 'south', 'east', 'west');

-- ── Check 4: no orphaned or incomplete cycles (expect 0 rows) ─
SELECT c.cycle_id, c.cycle_number, COUNT(s.snapshot_id) AS snapshot_count
  FROM cycles c
  LEFT JOIN queue_snapshots s ON s.cycle_id = c.cycle_id
 WHERE c.run_id = @rid
 GROUP BY c.cycle_id, c.cycle_number
HAVING snapshot_count <> 4;

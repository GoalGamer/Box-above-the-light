-- ─────────────────────────────────────────────────────────
-- Phase 5 — analysis queries
-- Run in MySQL Workbench. Each query is independent, so you can
-- run them one at a time (Ctrl+Enter) or all together
-- (Ctrl+Shift+Enter; each gets its own result tab).
-- ─────────────────────────────────────────────────────────

USE traffic_signal;

-- ── Query 1: green time per direction, across all runs ──────
-- Which direction gets green most, and for how long?
SELECT green_direction,
       COUNT(*)                       AS times_green,
       ROUND(AVG(green_duration), 1)  AS avg_green_s,
       MIN(green_duration)            AS shortest_green_s,
       MAX(green_duration)            AS longest_green_s,
       SUM(cars_cleared)              AS total_cars_cleared
  FROM cycles
 GROUP BY green_direction
 ORDER BY times_green DESC;

-- ── Query 2: summary of every run ───────────────────────────
-- Newest run first.
SELECT r.run_id,
       r.started_at,
       r.num_cycles,
       ROUND(AVG(c.green_duration), 1) AS avg_green_s,
       SUM(c.cars_cleared)             AS total_cars_cleared
  FROM simulation_runs r
  JOIN cycles c ON c.run_id = r.run_id
 GROUP BY r.run_id, r.started_at, r.num_cycles
 ORDER BY r.run_id DESC;

-- ── Query 3: cars cleared in each cycle of one run ──────────
-- Defaults to the latest run. To inspect another, replace the
-- subquery with a number, e.g.  SET @rid = 3;
SET @rid = (SELECT MAX(run_id) FROM simulation_runs);

SELECT cycle_number,
       green_direction,
       green_duration  AS green_s,
       cars_cleared
  FROM cycles
 WHERE run_id = @rid
 ORDER BY cycle_number;

-- ── Query 4: waiting time per direction, across all runs ────
SELECT direction,
       ROUND(AVG(wait_seconds), 1) AS avg_wait_s,
       MAX(wait_seconds)           AS max_wait_s
  FROM queue_snapshots
 GROUP BY direction
 ORDER BY avg_wait_s DESC;

-- ── Query 5: how queues change over a cycle, per direction ──
-- Positive = queue grows on average, negative = it shrinks.
-- (CAST to SIGNED is needed because the columns are UNSIGNED.)
SELECT direction,
       ROUND(AVG(CAST(cars_after AS SIGNED) - CAST(cars_before AS SIGNED)), 1)
                                   AS avg_net_change,
       ROUND(AVG(cars_before), 1)  AS avg_queue_in,
       ROUND(AVG(cars_after), 1)   AS avg_queue_out
  FROM queue_snapshots
 GROUP BY direction
 ORDER BY avg_net_change DESC;

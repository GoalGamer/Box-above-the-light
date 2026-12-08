-- ─────────────────────────────────────────────────────────
-- Traffic Signal Simulator — database setup
-- Run once in MySQL Workbench (File > Open SQL Script, then
-- click the lightning bolt to execute all statements).
-- ─────────────────────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS traffic_signal
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE traffic_signal;

-- ── App user ────────────────────────────────────────────────
-- Replace CHANGE_ME with your own password, and use the same
-- value for the DB_PASSWORD environment variable later.
CREATE USER IF NOT EXISTS 'signal_app'@'localhost' IDENTIFIED BY 'CHANGE_ME';
GRANT SELECT, INSERT, DELETE ON traffic_signal.* TO 'signal_app'@'localhost';
FLUSH PRIVILEGES;

-- ── Table 1: one row per program run ────────────────────────
CREATE TABLE IF NOT EXISTS simulation_runs (
    run_id      INT UNSIGNED NOT NULL AUTO_INCREMENT,
    started_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    num_cycles  INT UNSIGNED NOT NULL,
    PRIMARY KEY (run_id)
) ENGINE=InnoDB;

-- ── Table 2: one row per cycle (the "SIMULATION n" block) ───
CREATE TABLE IF NOT EXISTS cycles (
    cycle_id        INT UNSIGNED NOT NULL AUTO_INCREMENT,
    run_id          INT UNSIGNED NOT NULL,
    cycle_number    INT UNSIGNED NOT NULL,
    green_direction ENUM('north','south','east','west') NOT NULL,
    green_duration  DECIMAL(5,1) NOT NULL,
    cars_cleared    INT UNSIGNED NOT NULL,
    PRIMARY KEY (cycle_id),
    UNIQUE KEY uq_run_cycle (run_id, cycle_number),
    CONSTRAINT fk_cycles_run
        FOREIGN KEY (run_id) REFERENCES simulation_runs (run_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ── Table 3: four rows per cycle (one per direction) ────────
CREATE TABLE IF NOT EXISTS queue_snapshots (
    snapshot_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
    cycle_id      INT UNSIGNED NOT NULL,
    direction     ENUM('north','south','east','west') NOT NULL,
    cars_before   INT UNSIGNED NOT NULL,
    cars_after    INT UNSIGNED NOT NULL,
    growth_rate   DECIMAL(6,2) NOT NULL,
    wait_seconds  DECIMAL(8,1) NOT NULL,
    PRIMARY KEY (snapshot_id),
    UNIQUE KEY uq_cycle_direction (cycle_id, direction),
    CONSTRAINT fk_snapshots_cycle
        FOREIGN KEY (cycle_id) REFERENCES cycles (cycle_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ── Verify ──────────────────────────────────────────────────
SHOW TABLES;

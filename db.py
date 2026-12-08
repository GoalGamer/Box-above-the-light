import os
import mysql.connector
from mysql.connector import Error


class SimulationLogger:
    """
    Saves each simulation run to MySQL.

    If the database is unreachable (or DB_PASSWORD is not set), the logger
    disables itself and the simulation keeps running without saving.
    """

    def __init__(self):
        self.conn   = None
        self.cur    = None
        self.run_id = None

        try:
            self.conn = mysql.connector.connect(
                host     = os.getenv("DB_HOST", "localhost"),
                user     = os.getenv("DB_USER", "signal_app"),
                password = os.environ["DB_PASSWORD"],
                database = os.getenv("DB_NAME", "traffic_signal"),
            )
            self.cur = self.conn.cursor()
        except KeyError:
            print("  [DB] DB_PASSWORD is not set — running without saving.\n")
            self.conn = None
        except Error as e:
            print(f"  [DB] Could not connect ({e}) — running without saving.\n")
            self.conn = None

    @property
    def active(self) -> bool:
        return self.conn is not None and self.run_id is not None

    def start_run(self, num_cycles: int):
        """Insert one row into simulation_runs and remember its ID."""
        if self.conn is None:
            return
        try:
            self.cur.execute(
                "INSERT INTO simulation_runs (num_cycles) VALUES (%s)",
                (num_cycles,),
            )
            self.conn.commit()
            self.run_id = self.cur.lastrowid
            print(f"  [DB] Saving this run as run_id = {self.run_id}\n")
        except Error as e:
            print(f"  [DB] Could not start run ({e}) — running without saving.\n")
            self.conn.rollback()

    def log_cycle(self, cycle_number, direction, duration, cleared, snapshots):
        """
        Insert one cycle row plus one snapshot row per direction,
        committed together as a single transaction.

        snapshots: {direction_name: (cars_before, cars_after, growth_rate, wait_seconds)}
        """
        if not self.active:
            return
        try:
            self.cur.execute(
                """INSERT INTO cycles
                   (run_id, cycle_number, green_direction, green_duration, cars_cleared)
                   VALUES (%s, %s, %s, %s, %s)""",
                (self.run_id, cycle_number, direction, round(duration, 1), int(cleared)),
            )
            cycle_id = self.cur.lastrowid

            rows = [
                (cycle_id, name, int(before), int(after), growth, round(wait, 1))
                for name, (before, after, growth, wait) in snapshots.items()
            ]
            self.cur.executemany(
                """INSERT INTO queue_snapshots
                   (cycle_id, direction, cars_before, cars_after, growth_rate, wait_seconds)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                rows,
            )
            self.conn.commit()
        except Error as e:
            self.conn.rollback()
            print(f"  [DB] Cycle {cycle_number} not saved ({e})")

    def close(self):
        if self.conn is not None:
            self.cur.close()
            self.conn.close()

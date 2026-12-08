# Box-above-the-light
Traffic Light Control program, currently set for a 4 Lane 2-Way Junction. Take it from the top, let's see how complicated one can make this
# Traffic Signal Simulator

A Python program that decides which side of a 4-way junction should get a green light, and for how long, based on the number of cars waiting, how fast each queue is growing, and how long each side has waited. Every simulated cycle is saved to a MySQL database so runs can be compared later.

The junction is modelled as one direction green at a time (cars may turn any way, so no two sides can safely share a green).

## How it works

You enter the number of cars waiting and the growth rate (cars added per cycle) for each direction, then the number of cycles to simulate. For each cycle the program:

1. **Scores each direction** to pick who gets green:

   ```
   score = (cars waiting × 0.60) + (growth rate × 0.30) + (wait share × 0.10)
   ```

2. **Calculates the green duration** for the winner:

   ```
   duration = (cars × 2.0) + (growth × 4.0) + (wait share × 0.2)
   ```

   clamped between 8 and 60 seconds.

3. **Clears cars** from the green side at 1.2 cars per second.
4. **Updates the queues:** every side gains its growth rate, and every red side's wait time increases by the green duration plus a 3-second yellow.
5. **Saves the cycle** to MySQL.

"Wait share" is a direction's accumulated wait divided by the total wait across all directions, scaled by 10. It stops a quiet side from being ignored indefinitely.

## Files

| File | Purpose |
|---|---|
| `traffic_sim.py` | Main program: user input, scoring logic, simulation loop |
| `db.py` | `SimulationLogger` class: all MySQL code |
| `setup_traffic_signal.sql` | One-time script: creates the database, app user and tables |
| `verify_run.sql` | Checks that the latest run was saved correctly |
| `analysis_queries.sql` | Ready-made queries for comparing runs |

## Requirements

- Python 3
- MySQL Server 8.x
- MySQL Workbench (optional, for viewing data)
- `mysql-connector-python`

```bash
pip install mysql-connector-python
```

## Setup

1. Open `setup_traffic_signal.sql` in MySQL Workbench.
2. Replace `CHANGE_ME` with a password of your choice.
3. Run the whole script (lightning bolt). It creates the `traffic_signal` database, the `signal_app` user and three tables.

## Running

Put `traffic_sim.py` and `db.py` in the same folder, open a terminal there, and set the database password for that terminal session:

| Terminal | Command |
|---|---|
| Windows PowerShell | `$env:DB_PASSWORD="your_password"` |
| Windows CMD | `set DB_PASSWORD=your_password` |
| Mac / Linux | `export DB_PASSWORD="your_password"` |

Then run:

```bash
python traffic_sim.py      # Mac/Linux: python3 traffic_sim.py
```

Optional environment variables (defaults in brackets): `DB_HOST` (`localhost`), `DB_USER` (`signal_app`), `DB_NAME` (`traffic_signal`).

If the database cannot be reached, the program prints a `[DB]` warning and still runs, it just doesn't save anything.

## Example

Inputs: North 12 cars / growth 3, South 5 / 1, East 18 / 5, West 4 / 1, 3 cycles.

```
SIMULATION 1
  EAST — Green for 56.0s  (18 cars cleared)

  Queue going in :
    NORTH    12 cars
    SOUTH     5 cars
    EAST     18 cars ← green
    WEST      4 cars

  Queue going out:
    NORTH    15 cars  (waited 59s total)
    SOUTH     6 cars  (waited 59s total)
    EAST      5 cars  (just got green)
    WEST      5 cars  (waited 59s total)
```

The remaining cycles for these inputs are North for 42.7s (15 cleared) and East for 40.4s (10 cleared).

## Database layout

```
simulation_runs   one row per program run
      └── cycles            one row per cycle ("SIMULATION n")
              └── queue_snapshots   four rows per cycle, one per direction
```

Deleting a run also deletes its cycles and snapshots.

## Checking the data

- **`verify_run.sql`:** run after a test to confirm the latest run saved correctly. A 3-cycle run should give 1 run, 3 cycles and 12 snapshots.
- **`analysis_queries.sql`:** average green time per direction, a summary of every run, cycle-by-cycle results for one run, waiting times, and queue growth.

In Workbench, open a script with File > Open SQL Script and run all of it with `Ctrl+Shift+Enter` (`Cmd+Shift+Enter` on Mac).

## Configuration

The constants at the top of `traffic_sim.py` can be tuned:

| Constant | Default | Meaning |
|---|---|---|
| `MIN_GREEN` | 8 | Shortest green phase (seconds) |
| `MAX_GREEN` | 60 | Longest green phase (seconds) |
| `YELLOW_HOLD` | 3 | Yellow time between phases (seconds) |
| `SECS_PER_CAR` | 2.0 | Green seconds allocated per waiting car |
| `GROWTH_BONUS` | 4.0 | Extra seconds per unit of queue growth |
| `CLEAR_RATE` | 1.2 | Cars cleared per second of green |
| `WEIGHTS` | 0.60 / 0.30 / 0.10 | Scoring weights for queue, growth, wait |

## Limitations

- Car counts and growth rates are typed in by hand; the program does not read from a real sensor.
- Growth is a fixed number of cars per cycle for each direction, with no randomness or time-of-day pattern.
- The weights and constants were tuned by experimentation in simulations, not calibrated against real junction data.
- Results describe the scenarios you enter, not actual traffic at any real junction.

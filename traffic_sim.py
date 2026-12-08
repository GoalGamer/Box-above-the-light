from enum import Enum
from db import SimulationLogger

# ─────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────

MIN_GREEN    = 8
MAX_GREEN    = 60
YELLOW_HOLD  = 3
SECS_PER_CAR = 2.0
GROWTH_BONUS = 4.0
CLEAR_RATE   = 1.2   # cars cleared per second during green
WEIGHTS      = {"queue": 0.60, "growth": 0.30, "wait": 0.10}


class Direction(Enum):
    NORTH = "north"
    SOUTH = "south"
    EAST  = "east"
    WEST  = "west"


# ─────────────────────────────────────────────
# Logic
# ─────────────────────────────────────────────

def _score(d, counts, growths, wait):
    total_wait = sum(wait[x] for x in Direction) or 1
    wait_share = wait[d] / total_wait * 10
    return (
        counts[d]          * WEIGHTS["queue"]  +
        max(growths[d], 0) * WEIGHTS["growth"] +
        wait_share         * WEIGHTS["wait"]
    )


def _busiest(counts, growths, wait):
    return max(Direction, key=lambda d: _score(d, counts, growths, wait))


def _green_duration(d, counts, growths, wait):
    total_wait = sum(wait[x] for x in Direction) or 1
    wait_share = wait[d] / total_wait * 10
    dur = (
        counts[d]          * SECS_PER_CAR +
        max(growths[d], 0) * GROWTH_BONUS +
        wait_share         * 0.2
    )
    return max(MIN_GREEN, min(dur, MAX_GREEN))


# ─────────────────────────────────────────────
# User Input
# ─────────────────────────────────────────────

print("\n  JUNCTION SIGNAL SIMULATOR\n")
print("  Enter current conditions for each direction:\n")

counts  = {}
growths = {}

for d in Direction:
    print(f"  {d.value.upper()}")
    counts[d]  = float(input("    Cars currently waiting   : "))
    growths[d] = float(input("    Growth rate (cars/cycle) : "))
    print()

num_cycles = int(input("  How many cycles to simulate? "))
print()


# ─────────────────────────────────────────────
# Database
# ─────────────────────────────────────────────

logger = SimulationLogger()
logger.start_run(num_cycles)


# ─────────────────────────────────────────────
# Simulation
# ─────────────────────────────────────────────

wait = {d: 0.0 for d in Direction}

try:
    for cycle in range(1, num_cycles + 1):

        winner   = _busiest(counts, growths, wait)
        duration = _green_duration(winner, counts, growths, wait)
        cleared  = min(counts[winner], CLEAR_RATE * duration)
        before   = dict(counts)          # queue sizes going in

        print(f"SIMULATION {cycle}")
        print(f"  {winner.value.upper()} — Green for {duration:.1f}s  ({int(cleared)} cars cleared)\n")

        print("  Queue going in :")
        for d in Direction:
            marker = " ← green" if d == winner else ""
            print(f"    {d.value.upper():<5}  {int(counts[d]):>4} cars{marker}")

        # Update queues and wait times after the cycle
        phase_time = duration + YELLOW_HOLD

        counts[winner] = max(0.0, counts[winner] - cleared) + growths[winner]
        wait[winner]   = 0.0

        for d in Direction:
            if d != winner:
                counts[d] += growths[d]
                wait[d]   += phase_time

        print("\n  Queue going out:")
        for d in Direction:
            waited = f"  (waited {wait[d]:.0f}s total)" if d != winner else "  (just got green)"
            print(f"    {d.value.upper():<5}  {int(counts[d]):>4} cars{waited}")
        print()

        # Save this cycle to MySQL
        logger.log_cycle(
            cycle_number = cycle,
            direction    = winner.value,
            duration     = duration,
            cleared      = cleared,
            snapshots    = {
                d.value: (before[d], counts[d], growths[d], wait[d])
                for d in Direction
            },
        )
finally:
    logger.close()

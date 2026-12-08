#!/usr/bin/env python3
"""
Adaptive Traffic Light Control System for Silk Board Junction
Controls TL_center traffic light based on vehicle queue lengths
Uses SUMO TraCI API for real-time simulation control
"""

import os
import sys
import time
from datetime import datetime

# Add SUMO tools to path
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    print("ERROR: SUMO_HOME environment variable not set!")
    print("Please set SUMO_HOME to your SUMO installation directory.")
    sys.exit(1)

import traci
from sumolib import checkBinary

# ============================================================================
# CONFIGURATION
# ============================================================================

TRAFFIC_LIGHT_ID = "TL_center"

# Road IDs for each direction (based on silkboard_junction.net.xml)
APPROACH_ROADS = {
    'N': 'N_to_C_0',      # North approaching center
    'S': 'S_to_C_0',      # South approaching center
    'E': 'E_to_C_0',      # East approaching center
    'W': 'W_to_C_0'       # West approaching center
}

# Exit roads (opposite direction - used to prevent conflicts)
EXIT_ROADS = {
    'N': 'C_to_N_0',      # Traffic exiting to North
    'S': 'C_to_S_0',      # Traffic exiting to South
    'E': 'C_to_E_0',      # Traffic exiting to East
    'W': 'C_to_W_0'       # Traffic exiting to West
}

# Phase definitions (must match TL_center logic)
# Light indices: 0-1 (N-S lanes), 2-3 (S-N lanes), 4-5 (E-W lanes), 6-7 (W-E lanes), 8-15 (turns)
PHASE_NS = "ggggggggggggggg"   # North-South gets green (indices 0-3)
PHASE_EW = "rrrrrgggrrrrggg"   # East-West gets green (indices 4-7)
PHASE_RED = "rrrrrrrrrrrrrr"   # All red (safety)

# Adaptive control parameters
MIN_PHASE_DURATION = 10        # Minimum green light duration (seconds)
MAX_PHASE_DURATION = 60        # Maximum green light duration (seconds)
EXTENSION_INCREMENT = 5        # How much to extend phase if queue still exists (seconds)
QUEUE_THRESHOLD = 2            # Minimum vehicles to consider a queue
WEIGHT_QUEUE_LENGTH = 1.0      # Weight for queue length in decision making
WEIGHT_WAIT_TIME = 0.5         # Weight for cumulative wait time
ALL_RED_DURATION = 3           # Safety all-red phase (seconds)

# ============================================================================
# TRAFFIC QUEUE MONITORING
# ============================================================================

class TrafficMonitor:
    """Monitor vehicle positions and calculate queue metrics"""
    
    def __init__(self):
        self.previous_states = {}
        self.wait_times = {direction: 0 for direction in APPROACH_ROADS.keys()}
        self.cycle_count = 0
        
    def get_vehicles_on_edge(self, edge_id):
        """Get all vehicles currently on an edge"""
        try:
            return traci.edge.getLastStepVehicleIDs(edge_id)
        except:
            return []
    
    def calculate_queue_length(self, edge_id):
        """
        Calculate effective queue length (vehicles moving below threshold speed)
        """
        vehicles = self.get_vehicles_on_edge(edge_id)
        queue = 0
        
        for vehicle_id in vehicles:
            try:
                speed = traci.vehicle.getSpeed(vehicle_id)
                # Vehicles moving < 1 m/s are considered queued
                if speed < 1.0:
                    queue += 1
            except:
                continue
        
        return queue
    
    def get_direction_metrics(self):
        """
        Calculate metrics for each direction
        Returns dict with queue length and wait time for each direction
        """
        metrics = {}
        
        for direction, road_id in APPROACH_ROADS.items():
            queue_length = self.calculate_queue_length(road_id)
            
            # Accumulate wait time if vehicles are queued
            if queue_length > 0:
                self.wait_times[direction] += queue_length * 0.1  # Increment wait time
            else:
                self.wait_times[direction] = max(0, self.wait_times[direction] - 1)  # Decay
            
            metrics[direction] = {
                'queue': queue_length,
                'wait_time': self.wait_times[direction],
                'total_vehicles': len(self.get_vehicles_on_edge(road_id))
            }
        
        return metrics

# ============================================================================
# ADAPTIVE CONTROL LOGIC
# ============================================================================

class AdaptiveController:
    """Control traffic light phases based on adaptive algorithm"""
    
    def __init__(self):
        self.current_phase = 'NS'  # Start with NS phase
        self.phase_start_time = 0
        self.next_switch_time = MIN_PHASE_DURATION
        self.all_red_mode = False
        self.all_red_start = 0
        self.monitor = TrafficMonitor()
        self.log_file = open('adaptive_control.log', 'w')
        self.log_file.write("=== Adaptive Traffic Control Log ===\n")
        self.log_file.write(f"Start time: {datetime.now()}\n")
        self.log_file.write(f"Traffic Light ID: {TRAFFIC_LIGHT_ID}\n\n")
        self.log_file.flush()
    
    def calculate_priority_score(self, metrics):
        """
        Calculate priority scores for each phase
        NS phase vs EW phase
        """
        ns_queue = metrics['N']['queue'] + metrics['S']['queue']
        ew_queue = metrics['E']['queue'] + metrics['W']['queue']
        
        # Weight combination of queue and wait time
        ns_score = (ns_queue * WEIGHT_QUEUE_LENGTH + 
                   (metrics['N']['wait_time'] + metrics['S']['wait_time']) * WEIGHT_WAIT_TIME)
        
        ew_score = (ew_queue * WEIGHT_QUEUE_LENGTH + 
                   (metrics['E']['wait_time'] + metrics['W']['wait_time']) * WEIGHT_WAIT_TIME)
        
        # Direction-specific bias for busier corridors (Bangalore traffic patterns)
        # North-South tends to be heavier in morning rush
        ns_score *= 1.1
        
        return {
            'NS': ns_score,
            'EW': ew_score,
            'total_ns': ns_queue,
            'total_ew': ew_queue
        }
    
    def should_switch_phase(self, current_time, metrics):
        """
        Determine if phase should be switched
        """
        # Check minimum phase duration
        time_in_phase = current_time - self.phase_start_time
        
        if time_in_phase < MIN_PHASE_DURATION:
            return False
        
        # Get priority scores
        scores = self.calculate_priority_score(metrics)
        
        # Determine if opposite phase has significant demand
        if self.current_phase == 'NS':
            opposite_score = scores['EW']
            current_score = scores['NS']
        else:
            opposite_score = scores['NS']
            current_score = scores['EW']
        
        # Switch if opposite phase has significantly more demand
        # or if current phase has no queue and enough time passed
        if opposite_score > current_score * 1.5:
            return True
        
        # Auto-switch after max duration even if demand remains
        if time_in_phase >= MAX_PHASE_DURATION:
            return True
        
        return False
    
    def determine_next_phase(self, metrics):
        """
        Determine which phase should be next based on demand
        """
        scores = self.calculate_priority_score(metrics)
        
        if scores['NS'] >= scores['EW']:
            return 'NS'
        else:
            return 'EW'
    
    def set_light_state(self, phase):
        """
        Set traffic light to specified phase
        """
        try:
            if phase == 'NS':
                state = "gggggggrrrrggg"  # NS gets green, EW gets red
            elif phase == 'EW':
                state = "rrrrggggggggggg"  # EW gets green, NS gets red
            else:
                state = "rrrrrrrrrrrrrr"  # Safety: all red
            
            traci.trafficlight.setRedYellowGreenState(TRAFFIC_LIGHT_ID, state)
        except Exception as e:
            self.log(f"ERROR setting light state: {e}")
    
    def log(self, message):
        """Log message to file and console"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        print(full_message)
        self.log_file.write(full_message + "\n")
        self.log_file.flush()
    
    def control_step(self, current_time):
        """
        Main control step - called each simulation step
        """
        # Get current traffic metrics
        metrics = self.monitor.get_direction_metrics()
        
        # Handle all-red safety phase
        if self.all_red_mode:
            if current_time - self.all_red_start >= ALL_RED_DURATION:
                self.all_red_mode = False
                self.current_phase = self.determine_next_phase(metrics)
                self.phase_start_time = current_time
                self.set_light_state(self.current_phase)
                self.log(f"Exiting all-red, switching to {self.current_phase} phase")
            return
        
        # Check if we should switch phase
        if self.should_switch_phase(current_time, metrics):
            # Switch to all-red first for safety
            self.set_light_state('RED')
            self.all_red_mode = True
            self.all_red_start = current_time
            
            next_phase = self.determine_next_phase(metrics)
            self.log(f"Phase switch: {self.current_phase} -> {next_phase} (Safety all-red enabled)")
            
            # Log metrics
            ns_q = metrics['N']['queue'] + metrics['S']['queue']
            ew_q = metrics['E']['queue'] + metrics['W']['queue']
            self.log(f"  Queue status - N: {metrics['N']['queue']}, S: {metrics['S']['queue']}, "
                    f"E: {metrics['E']['queue']}, W: {metrics['W']['queue']} "
                    f"(Total NS: {ns_q}, EW: {ew_q})")
        else:
            # Maintain current phase, possibly extend
            time_in_phase = current_time - self.phase_start_time
            
            # Log periodic status
            if int(current_time) % 10 == 0 and int(current_time) != int(current_time - 0.1):
                ns_q = metrics['N']['queue'] + metrics['S']['queue']
                ew_q = metrics['E']['queue'] + metrics['W']['queue']
                self.log(f"Cycle - Phase: {self.current_phase}, Time: {time_in_phase:.1f}s, "
                        f"NS Queue: {ns_q}, EW Queue: {ew_q}")
    
    def cleanup(self):
        """Cleanup resources"""
        self.log_file.close()

# ============================================================================
# MAIN SIMULATION LOOP
# ============================================================================

def main():
    """Main simulation execution"""
    
    # Verify SUMO binary
    sumoBinary = checkBinary('sumo')
    if not sumoBinary:
        print("ERROR: Could not find SUMO binary")
        sys.exit(1)
    
    print("\n" + "="*70)
    print("ADAPTIVE TRAFFIC LIGHT CONTROL SYSTEM - SILK BOARD JUNCTION")
    print("="*70)
    print(f"SUMO Binary: {sumoBinary}")
    print(f"Config File: silkboard.sumocfg")
    print(f"Traffic Light ID: {TRAFFIC_LIGHT_ID}")
    print("="*70 + "\n")
    
    # Start SUMO (without GUI flag for compatibility)
    traci.start([sumoBinary, "-c", "silkboard.sumocfg"])
    
    print("✓ SUMO simulation started")
    print("✓ TraCI connection established")
    print("✓ Starting adaptive control algorithm\n")
    print("📊 Simulation running (no GUI - results logged to adaptive_control.log)\n")
    
    # Initialize controller
    controller = AdaptiveController()
    controller.log("Adaptive traffic control system initialized")
    controller.log(f"Configuration: MIN={MIN_PHASE_DURATION}s, MAX={MAX_PHASE_DURATION}s, "
                   f"ALL_RED={ALL_RED_DURATION}s")
    
    try:
        step = 0
        
        while traci.simulation.getMinExpectedNumber() > 0:
            current_time = traci.simulation.getCurrentTime() / 1000.0  # Convert to seconds
            
            # Perform adaptive control
            controller.control_step(current_time)
            
            # Advance simulation
            traci.simulationStep()
            step += 1
            
            # Progress indicator
            if step % 3600 == 0:  # Every 360 real seconds (6 minutes simulation time at 0.1s steps)
                sim_minutes = current_time / 60
                print(f"  Progress: {sim_minutes:.1f} minutes simulated time...")
        
        print("\n✓ Simulation completed successfully")
        
    except KeyboardInterrupt:
        print("\n\n⚠ Simulation interrupted by user")
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        controller.cleanup()
        traci.close()
        print("✓ Simulation closed")
        print(f"\nLog file: adaptive_control.log")
        print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    main()

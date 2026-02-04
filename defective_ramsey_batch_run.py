#!/usr/bin/env python3
# defective_ramsey_batch_run.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Batch execution manager for Defective Ramsey Number searches.

DESCRIPTION:
    This script utilizes Python's `concurrent.futures.ThreadPoolExecutor` to run 
    multiple instances of `defective_ramsey_run.py` in parallel. It manages a 
    queue of experiment chains (tasks) and provides a real-time CLI dashboard 
    to monitor the status of active workers, completed chains, and current 
    computation orders.

USAGE:
    1. Define your experiments in the `generate_tasks()` function.
    2. Adjust `MAX_WORKERS` based on your CPU core count.
    3. Run the script directly:
       $ python defective_ramsey_batch_run.py

DATA STRUCTURES:
    - Task Chain: A list of dictionary objects, where each dictionary represents 
      a specific experiment configuration (e.g., {'class': 'perfect', 'k': 1, ...}).
    - Tasks are processed sequentially within a chain, but chains run in parallel.
"""

import cmd
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime

# ==============================================================================
# CONFIGURATION
# ==============================================================================

MAX_WORKERS = 4             # Adjust based on your CPU core count
PYTHON_EXE = sys.executable  # Current python interpreter path

# ==============================================================================
# UI HELPERS (Dashboard Logic)
# ==============================================================================

LAST_DASHBOARD_HEIGHT = 0

def clear_dashboard():
    """
    Clears the previously printed dashboard lines from the console
    to prevent spamming, allowing permanent logs to be printed cleanly.
    """
    global LAST_DASHBOARD_HEIGHT
    if LAST_DASHBOARD_HEIGHT > 0:
        for _ in range(LAST_DASHBOARD_HEIGHT):
            sys.stdout.write("\033[F") # Cursor Up
            sys.stdout.write("\033[K") # Clear Line
        LAST_DASHBOARD_HEIGHT = 0

def print_dashboard(active_futures, future_map, chains, completed_chains_count):
    """
    Prints a live status block at the bottom of the terminal.
    Shows which chain/task each worker is currently processing.
    """
    global LAST_DASHBOARD_HEIGHT
    
    lines = []
    lines.append(f"{'='*60}")
    lines.append(f" ACTIVE WORKERS:     {len(active_futures)}/{MAX_WORKERS}")
    lines.append(f" COMPLETED CHAINS:   {completed_chains_count}/{len(chains)}") 
    lines.append(f"{'-'*60}")
    
    # Sort futures by Chain ID for consistent display
    sorted_futures = sorted(active_futures, key=lambda f: future_map[f][0] if f in future_map else 9999)

    for f in sorted_futures:
        if f not in future_map: continue
        chain_idx, task_idx = future_map[f]
        
        current_chain = chains[chain_idx]
        task = current_chain[task_idx]
        total_tasks = len(current_chain)
        
        # Calculate Remaining
        completed = task_idx 
        
        status_line = (f" [Chain {chain_idx}] "
                       f"Task: {completed + 1}/{total_tasks} "
                       f"| Running: R^{task['class']} k={task['k']} i={task['i']} j={task['j']}")
        lines.append(status_line)
    
    lines.append("=" * 60)
    
    # Print and track height to clear later
    print("\n".join(lines))
    LAST_DASHBOARD_HEIGHT = len(lines)
    sys.stdout.flush()

# ==============================================================================
# TASK GENERATOR (Change This to Define Different Experiments)
# ==============================================================================

def generate_tasks():
    """
    Defines chains of experiments to be executed.
    Each 'Chain' consists of tasks that must be executed sequentially.
    If a task in a chain fails (timeouts), subsequent tasks in that chain are skipped (pruned).
    """
    # target_classes = ["all", "perfect", "bipartite", "chordal", "interval", "unit_interval", f"K{alpha}-free"]
    list_of_chains = []

    def _single_tasks():
        chain = []
        task = {
            "class": "interval",
            "k": 1,
            "i": 7,
            "j": 7,
            "timeout": 10*60*60,
            "mem_limit": 1
        }
        chain.append(task)
        return chain
    #list_of_chains.append(_single_tasks())
    
    def incremental_j_chains():
    ### Combinations of (Class, k, i) with increasing j
    # --- CONFIGURATION ---
        target_classes = [ "unit_interval", "interval"]              
        default_timeout = 2*60*60   

    # --- CHAIN GENERATION ---
        chains = []
        for graph_class in target_classes:
            for k in [1, 2, 3, 4]:
                for i in range(k+2, k+12):
                
                    # Start a new chain for specific (Class, k, i) combination
                    current_chain = []

                    for j in range(k+2, k+12):
                        task = {
                            "class": graph_class,
                            "k": k,
                            "i": i,
                            "j": j,
                            "timeout": default_timeout
                        }
                        current_chain.append(task)
                
                    if current_chain:
                        chains.append(current_chain)
        return chains
    #list_of_chains.extend(incremental_j_chains())
    
    def incremental_k_chains():
        ### Graph Classes with increasing k and fixed (i, j)
        # --- CONFIGURATION ---
        target_classes = [f"K{alpha}-free" for alpha in range(3, 9)]
        k_range = range(0, 8)   
        default_timeout = 1*60*60 

        # --- CHAIN GENERATION ---
        chains = []
        for graph_class in target_classes:

            # Start a single chain for this Class
            current_chain = []

            for k in k_range:
                i = 0      
                j = k + 2  

                task = {
                    "class": graph_class,
                    "k": k,
                    "i": i, 
                    "j": j,
                    "timeout": default_timeout
                }
                current_chain.append(task)

            if current_chain:
                chains.append(current_chain)
        return chains
    #list_of_chains.extend(incremental_k_chains())       
    
    def k3free_conjecture_chains():
        ### K3-free conjecture 
        # --- CONFIGURATION ---
        target_classes = ["K3-free"]              
        default_timeout = 600  

        # --- CHAIN GENERATION ---
        chains = []
        for graph_class in target_classes:
            for t in range(2, 10):
                current_chain = []
                for k in range(t, 10):
                    task = {
                        "class": graph_class,
                        "k": k,
                        "i": 0,
                        "j": k+t,
                        "timeout": default_timeout
                    }
                    current_chain.append(task)

                if current_chain:
                    chains.append(current_chain) 
        return chains
    #list_of_chains.extend(k3free_conjecture_chains())       
    
    # -----------------------------------------------------------------------------
    def _single_tasks1():
        chain = []
        task = {
            "class": "interval",
            "k": 1,
            "i": 7,
            "j": 7,
            "mem_limit": 2
        }
        chain.append(task)
        return chain
    #list_of_chains.append(_single_tasks1())

    def _single_tasks2():
        chain = []
        task = {
            "class": "unit_interval",
            "k": 1,
            "i": 7,
            "j": 7,
            "mem_limit": 3
        }
        chain.append(task)
        return chain
    list_of_chains.append(_single_tasks2())

    def incremental_j_chains1():
    ### Combinations of (Class, k, i) with increasing j
    # --- CONFIGURATION ---
        target_classes = [f"K{alpha}-free" for alpha in range(3, 9)]
        default_timeout = 60*60              

    # --- CHAIN GENERATION ---
        chains = []
        for graph_class in target_classes:
            for k in range(1, 11):
                for i in [0]:

                    # Start a new chain for specific (Class, k, i) combination
                    current_chain = []

                    for j in range(2, 15):
 
                        task = {
                            "class": graph_class,
                            "k": k,
                            "i": i,
                            "j": j,
                            "timeout": default_timeout,
                            "mem_limit": 3  
                        }
                        current_chain.append(task)
                
                    if current_chain:
                        chains.append(current_chain)
        return chains
    #list_of_chains.extend(incremental_j_chains1())
    def incremental_j_chains2():
    ### Combinations of (Class, k, i) with increasing j
    # --- CONFIGURATION ---
        target_classes = [ "unit_interval", "interval"]              
        default_timeout = 4*60*60   

    # --- CHAIN GENERATION ---
        chains = []
        for graph_class in target_classes:
            for k in [1,2,3,4]:
                for i in range(k+2, k+12):
                
                    # Start a new chain for specific (Class, k, i) combination
                    current_chain = []


                    for j in range(k+2, k+12):
                        task = {
                            "class": graph_class,
                            "k": k,
                            "i": i,
                            "j": j,
                            "timeout": default_timeout,
                            "mem_limit": 2
                        }
                        current_chain.append(task)
                
                    if current_chain:
                        chains.append(current_chain)
        return chains
    list_of_chains.extend(incremental_j_chains2())
    
    return list_of_chains

# ==============================================================================
# BATCH RUNNER
# ==============================================================================

def run_command(task):
    """
    Executes a single experiment command and returns the result status.
    Returns: (Success_Boolean, Task_Object)
    """
    cmd = [
        PYTHON_EXE, "defective_ramsey_run.py",
        "-k", str(task["k"]),
        "-i", str(task["i"]),
        "-j", str(task["j"]),
        "-c", task["class"]
    ]

    if task.get("timeout", False):
        cmd.append("--timeout")
        cmd.append(str(task['timeout']))

    if task.get("mem_limit", False):
        cmd.append("--memory-limit")
        cmd.append(str(task['mem_limit']))

    if task.get("reset", False):
        cmd.append("--reset")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode, task, result.stderr

    except Exception as e:
        return -999, task, str(e)

def main():
    chains = generate_tasks()
    print(f"--- Batch Process Started ---")
    
    # Queue of chain indices to be processed
    chain_queue = list(range(len(chains)))

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        
        future_map = {}
        active_futures = set()
        completed_chains = 0  

        # Helper function to submit new chains until MAX_WORKERS is reached
        def fill_worker_pool():
            while chain_queue and len(active_futures) < MAX_WORKERS:
                next_chain_idx = chain_queue.pop(0)
                chain = chains[next_chain_idx]
                
                if not chain: 
                    # If a chain is empty, mark as completed immediately
                    nonlocal completed_chains
                    completed_chains += 1
                    continue

                first_task = chain[0]
                future = executor.submit(run_command, first_task)
                active_futures.add(future)
                future_map[future] = (next_chain_idx, 0)

        # Initial fill of the worker pool
        fill_worker_pool()

        # Initial Dashboard Draw
        print_dashboard(active_futures, future_map, chains, completed_chains)

        # Process tasks as they finish
        while active_futures:
            # Wait for at least one future to complete
            done, not_done = wait(active_futures, return_when=FIRST_COMPLETED)
            
            # 1. Clear the old dashboard
            clear_dashboard()

            # 2. Process completed tasks
            for future in done:
                active_futures.remove(future)
                
                if future not in future_map: continue
                chain_idx, task_idx = future_map.pop(future)
                
                # Get Result
                try:
                    return_code, task, error_msg = future.result()
                except Exception as e:
                    print(f"[CRITICAL ERROR] Worker failed: {e}")
                    return_code = -999
                    
                current_chain = chains[chain_idx]
                is_success = False

                # Handle Status & Logging
                date_time = datetime.now().strftime("%d.%m.%Y %H:%M")
                log_prefix = f"[{date_time}] [Chain {chain_idx}] | R^{task['class']} k={task['k']} i={task['i']} j={task['j']}"
                
                if return_code == 0:
                    print(f"    ✅ {log_prefix} -> DONE")
                    is_success = True
                elif return_code == 50:
                    print(f"    ⏩ {log_prefix} -> PRECOMPUTED")
                    is_success = True
                elif return_code == 124:
                    print(f"    ⏰ {log_prefix} -> TIMEOUT")
                elif return_code == 3:
                    print(f"    💾 {log_prefix} -> MEMORY LIMIT")
                else:
                    print(f"    ❌ {log_prefix} -> ERROR: {return_code}")
                    if error_msg: print(f"   Details: {error_msg.strip()}")

                # Submit Next Task or Finish Chain
                chain_finished = False

                if is_success:
                    next_task_idx = task_idx + 1
                    if next_task_idx < len(current_chain):
                        # Continue with the next task in the SAME chain
                        next_task = current_chain[next_task_idx]
                        new_future = executor.submit(run_command, next_task)
                        active_futures.add(new_future)
                        future_map[new_future] = (chain_idx, next_task_idx)
                    else:
                        print(f"🏁 Chain {chain_idx} finished all tasks.")
                        chain_finished = True
                else:
                    print(f"🚫 Chain {chain_idx} stopped.")
                    chain_finished = True
                
                # If the chain has finished (success or fail), pull a new one from the queue
                if chain_finished:
                    completed_chains += 1
                    fill_worker_pool()

            # 3. Redraw the dashboard
            print_dashboard(active_futures, future_map, chains, completed_chains)

    clear_dashboard()
    print(f"ALL BATCH OPERATIONS COMPLETED.")


if __name__ == "__main__":
    main()
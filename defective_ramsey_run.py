#!/usr/bin/env python3
# defective_ramsey_run.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Command Line Interface (CLI) entry point for a single Defective Ramsey Number search.

DESCRIPTION:
    This script orchestrates the search for a specific Ramsey number R_k(i, j) 
    within a target graph class. It handles argument parsing, database checks,
    checkpointing for long-running processes, and invokes the main search engine.

USAGE:
    Run from the command line with required parameters:
    $ python defective_ramsey_run.py -k 1 -i 4 -j 8 -c perfect --timeout 3600

Arguments:
      -k,              : (int) Max defects allowed.
      -i,              : (int) Target size for the k-dense set.
      -j,              : (int) Target size for the k-sparse set.
      -c, --class      : (str) Graph class (e.g., 'perfect', 'chordal', 'bipartite', 'K3-free').
                         Default: 'all'.
      --timeout        : (int, optional) Stop execution after N seconds.
      --reset          : (flag) Ignore existing checkpoints and database entries to start fresh.
      --save-subextremals : (flag) Save .g6 files for every intermediate order (useful for analysis),

OUTPUTS:
    1. **Console:** Real-time progress logs (Current Order, Graph Count, Time Elapsed).
    2. **Database:** Saves the final result (R number, count, time) to `defective_ramsey_results.db`.
    3. **Filesystem:**
       - Extremal graphs are saved to: `data/{class}/k{k}/R_{class}_.../extremals.g6` (and .txt).
       - Search logs are saved to `search.log` in the same directory.
       - If enabled, sub-extremal graphs are saved as `order_{n}_subextremals.g6`.      

DATA STRUCTURES:
    - Graphs are passed between functions using the Adjacency List format 
      (List of Lists). See `dr_engine.py` for details.
    - Checkpoints are stored as pickled dictionaries containing the current 
      search order and the list of sub-extremal graphs.

REFERENCES:
    Implements the generation algorithm described in the paper:
    Demirci, Y. E., Ekim, T., & Yıldız, M. A. (2023). Defective Ramsey Numbers and Defective Cocolorings in Some Subclasses of Perfect Graphs.
"""

import argparse
from html import parser
import time
import itertools
import sys
import logging
import threading
import os
import signal

import dr_engine
import dr_database
import dr_utils 

# ==============================================================================
# MEMORY WATCHDOG SYSTEM
# ==============================================================================
MEMORY_LIMIT_HIT = False

def memory_watchdog(limit_gb, interval=10.0):
    """
    Runs in a background thread. Checks RSS memory usage every 'interval' seconds.
    If usage exceeds 'limit_gb', it sends a SIGINT (Ctrl+C) signal to the main process.
    """
    global MEMORY_LIMIT_HIT
    limit_kb = limit_gb * 1024 * 1024  # Convert GB to KB
    pid = os.getpid()
    
    # print(f"[WATCHDOG] Monitoring memory. Limit: {limit_gb} GB") 

    while True:
        try:
            # Reading /proc/self/status is the most reliable way on Linux/WSL without external libs
            with open(f"/proc/{pid}/status", "r") as f:
                for line in f:
                    if line.startswith("VmRSS:"): # VmRSS = Real physical RAM usage
                        parts = line.split()
                        current_kb = int(parts[1])
                        
                        if current_kb > limit_kb:
                            MEMORY_LIMIT_HIT = True
                            # Send SIGINT to self (simulates a Ctrl+C)
                            os.kill(pid, signal.SIGINT)
                            return
                        break
        except Exception:
            # If file reading fails, just continue
            pass
            
        time.sleep(interval)


def main():
    # ------------------------------------------------------------------
    # Argument Parsing
    # ------------------------------------------------------------------
    parser = argparse.ArgumentParser(description="Defective Ramsey Number Search Engine")
    
    # Required Parameters
    parser.add_argument("-k", type=int, required=True, help="Max defects (k)")
    parser.add_argument("-i", type=int, required=True, help="Target set size (i)")
    parser.add_argument("-j", type=int, required=True, help="Target set size (j)")
    
    # Optional Parameters
    parser.add_argument("-c", "--class", dest="graph_class", type=str, default="all", 
                        help="Graph class (all, perfect, bipartite, chordal, interval, unit_interval, Ka-free)")
    parser.add_argument("--timeout", type=int, default=None, help="Stop execution after N seconds")
    parser.add_argument("--memory-limit", type=float, default=0, help="Memory limit in GB (0 = No limit)")
    parser.add_argument("--reset", action="store_true", help="Ignore checkpoints and start fresh")
    parser.add_argument("--save-subextremals", action="store_true", 
                        help="Save .g6 files for every order")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Initialization & Checks
    # ------------------------------------------------------------------
    
    # Setup Logging
    dr_utils.setup_logging(args.k, args.i, args.j, args.graph_class)
    
    # Check Database
    existing_result = dr_database.get_existing_result(args.k, args.i, args.j, args.graph_class)
    
    if existing_result and not args.reset:
        r_num, count, path, total_time = existing_result

        if r_num == -1:
            print(f"\n[INFO] Previous run TIMED OUT after {total_time:.0f}s. Retrying: R^[{args.graph_class}]_{args.k}({args.i}, {args.j})")
        elif r_num == -2:
            print(f"\n[INFO] Previous run hit the MEMORY LIMIT. Retrying: R^[{args.graph_class}]_{args.k}({args.i}, {args.j})")
        else:
            print(f"\n[INFO] This Ramsey Number is already in the database!")
            print(f"        R_{args.k}({args.i}, {args.j}) = {r_num}")
            print(f"        Extremal Graphs: {count}")
            print(f"        File: {path}")
            print(f"        Total Computation Time: {total_time:.2f}s")
            print("        Use --reset to force recalculation.\n")
            sys.exit(50)
    else:
        print(f"\n[INFO] New Search Started: R^[{args.graph_class}]_{args.k}({args.i}, {args.j})")

    # Check Checkpoint
    start_order = 1
    current_graphs = [[[]]] 
    checkpointed_time = 0.0
    
    if not args.reset:
        loaded_order, loaded_graphs, loaded_time = dr_utils.load_checkpoint(args.k, args.i, args.j, args.graph_class)
        if loaded_order:
            start_order = loaded_order
            current_graphs = loaded_graphs
            checkpointed_time = loaded_time

    # Start Watchdog Thread (if memory limit set)
    if args.memory_limit > 0:
        # Daemon=True ensures thread dies when main program exits
        t = threading.Thread(target=memory_watchdog, args=(args.memory_limit,), daemon=True)
        t.start()

    # ------------------------------------------------------------------
    # Main Search Loop
    # ------------------------------------------------------------------
    
    cumulative_timing = {
        "generation": 0.0,
        "recognition": 0.0,
        "defective_set_search": 0.0,
        "isomorphism": 0.0
    }
    session_start_time = time.time()
    total_time = checkpointed_time

    msg=f"Starting from Order: {start_order} | Graph Count: {len(current_graphs)} | Total Time: {total_time:.2f}s"
    print(f"{msg}")
    logging.info(f"{msg}")

    # Iterate n from start_order + 1 upwards
    for n in itertools.count(start_order + 1):
        step_start_time = time.time()

        # Reset the global stats in dr_engine to 0.0 at the start of every order.
        dr_engine.TIMING_STATS["generation"] = 0.0
        dr_engine.TIMING_STATS["recognition"] = 0.0
        dr_engine.TIMING_STATS["defective_set_search"] = 0.0

        try:
            next_gen = dr_engine.find_unique_extremals(
                k_max_defects=args.k,
                i_target_size=args.i,
                j_target_size=args.j,
                graph_class=args.graph_class,
                current_order=n,
                subextremal_graphs=current_graphs,
                time_start=session_start_time, 
                timeout=args.timeout 
            )
            
            next_graphs = list(next_gen)

            # Calculate Timings
            step_time = time.time() - step_start_time
            session_time = time.time() - session_start_time
            total_time = checkpointed_time + session_time
            step_time_gen = dr_engine.TIMING_STATS["generation"]
            step_time_rec = dr_engine.TIMING_STATS["recognition"]
            step_time_set = dr_engine.TIMING_STATS["defective_set_search"]
            step_time_iso = step_time - step_time_gen - step_time_rec - step_time_set
            if step_time_iso < 0: step_time_iso = 0.0

            cumulative_timing["generation"] += step_time_gen
            cumulative_timing["recognition"] += step_time_rec
            cumulative_timing["defective_set_search"] += step_time_set
            cumulative_timing["isomorphism"] += step_time_iso

            if args.timeout and session_time > args.timeout:
                msg=f"[TIMEOUT] Reached limit of {args.timeout}s. Stopping."
                print(f"{msg}")
                logging.info(f"{msg}")
                msg=f"Current Session Profile: Gen: {cumulative_timing['generation']:.3f}s | Recog: {cumulative_timing['recognition']:.3f}s | Sets: {cumulative_timing['defective_set_search']:.3f}s | Iso: {cumulative_timing['isomorphism']:.3f}s"
                print(f"{msg}")
                logging.info(f"{msg}")

                dr_database.save_result(
                    args.k, args.i, args.j, args.graph_class,
                    -1,                 # Sentinel Value for Timeout
                    0,
                    None,
                    args.timeout        # The time it took to fail
                )
                sys.exit(124)

        except KeyboardInterrupt:
            global MEMORY_LIMIT_HIT
            if MEMORY_LIMIT_HIT:
                msg=f"[MEM_LIMIT] Reached limit of {args.memory_limit}GB. Stopping."
                print(f"{msg}")
                logging.info(f"{msg}")
                msg=f"Current Session Profile: Gen: {cumulative_timing['generation']:.3f}s | Recog: {cumulative_timing['recognition']:.3f}s | Sets: {cumulative_timing['defective_set_search']:.3f}s | Iso: {cumulative_timing['isomorphism']:.3f}s"
                print(f"{msg}")
                logging.info(f"{msg}")
            
                dr_database.save_result(
                    args.k, args.i, args.j, args.graph_class,
                    -2,                 # Sentinel Value for Memory Limit
                    0,
                    None,
                    time.time() - session_start_time          
                )
                sys.exit(3) 
            else:
                print("\n[STOP] User interrupted execution.")
                logging.warning("[STOP] User interrupted execution.")
                sys.exit(1)

        count = len(next_graphs)
        msg=f"New Step: Order {n} | Graph Count: {count} | Step Time:{step_time:.2f}s | Session Time: {session_time:.2f}s | Total Time: {total_time:.2f}s"
        print(f"{msg}")
        logging.info(f"{msg}")
        msg=f"        [PROFILE] Gen: {step_time_gen:.3f}s | Recog: {step_time_rec:.3f}s | Sets: {step_time_set:.3f}s | Iso: {step_time_iso:.3f}s"
        print(f"{msg}")
        logging.info(f"{msg}")
        
        # ------------------------------------------------------------------
        # Result Check
        # ------------------------------------------------------------------
        
        if count == 0:
            # Ramsey Number Found
            def_ramsey_num = n
            
            msg=f"Defective Ramsey Number Found!"
            print(f"\n{msg}")
            logging.info(f"{msg}")
            msg=f"R^[{args.graph_class}]_{args.k}({args.i}, {args.j}) = {def_ramsey_num}"
            print(f"{msg}")
            logging.info(f"{msg}")
            msg=f"Extremal Graph Count: {len(current_graphs)}"
            print(f"{msg}")
            logging.info(f"{msg}")
            msg=f"Total Time: {total_time:.2f}s | Session Time: {session_time:.2f}s"
            print(f"{msg}")
            logging.info(f"{msg}")
            msg=f"Current Session Profile: Gen: {cumulative_timing['generation']:.3f}s | Recog: {cumulative_timing['recognition']:.3f}s | Sets: {cumulative_timing['defective_set_search']:.3f}s | Iso: {cumulative_timing['isomorphism']:.3f}s"
            print(f"{msg}")
            logging.info(f"{msg}")

            # Save Extremal Graphs
            file_path = dr_utils.save_extremals_graphs(
                args.k, args.i, args.j, args.graph_class, 
                current_graphs
            )
            
            # Save to Database
            dr_database.save_result(
                args.k, args.i, args.j, args.graph_class,
                def_ramsey_num,
                len(current_graphs),
                file_path,
                total_time
            )
            
            # Delete Checkpoint
            dr_utils.delete_checkpoint(args.k, args.i, args.j, args.graph_class)

            # Exit loop
            break
        
        # ------------------------------------------------------------------
        # Checkpointing
        # ------------------------------------------------------------------
        
        # Update current graphs for the next iteration
        current_graphs = next_graphs
        
        # Save Checkpoint (for Resume)
        dr_utils.save_checkpoint(
            args.k, args.i, args.j, args.graph_class, 
            n, 
            current_graphs, 
            total_time
        )
        
        # Save Subextremals (.g6) if requested
        if args.save_subextremals:
            dr_utils.save_subextremal_graphs(
                args.k, args.i, args.j, args.graph_class, 
                n, 
                current_graphs,
                save_g6=True, 
                save_txt=False
            )
            


if __name__ == "__main__":
    main()
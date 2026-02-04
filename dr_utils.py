#!/usr/bin/env python3
# dr_utils.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Utility functions for file I/O, format conversion, and logging.

DESCRIPTION:
    Provides helper tools used throughout the codebase, including Graph6 
    format conversion, checkpoint management (pickle), and directory structure 
    creation.

DATA STRUCTURES:
    - **Graph6 Format:** A compact string representation of adjacency matrices 
      used for saving storage space.
    - **Adjacency List:** Converted to/from Graph6 for processing.
    - **NetworkX Graph:** Converted from Adjacency List for visualization.

REFERENCES:
    Graph6 format specification: https://users.cecs.anu.edu.au/~bdm/data/formats.html
"""

import os
import pickle
import logging
import networkx as nx

# Base directory for all data output
DATA_DIR = "data"

# ----------------------------------------------------------------------
# Conversion Tools
# ----------------------------------------------------------------------

def adj_list_to_graph6(adj_list):
    """
    Converts an adjacency list to the standard Graph6 format.
    Ref: https://users.cecs.anu.edu.au/~bdm/data/formats.html
    """
    n = len(adj_list)
    if n == 0: return "?"

    # 1. Encode N (Order)
    res = ""
    if n < 63:
        res = chr(n + 63)
    elif n < 258048:
        # Standard header for large graphs: '~' followed by 3 bytes
        res = "~" 
        res += chr((n >> 12) + 63)       # Top 6 bits
        res += chr(((n >> 6) & 63) + 63) # Middle 6 bits
        res += chr((n & 63) + 63)        # Bottom 6 bits
    else:
        raise ValueError("Graph too large for this implementation (N >= 258048)")

    # 2. Build Bit Vector (Upper Triangle)
    bit_buffer = 0
    bit_count = 0
    
    for col in range(1, n):
        for row in range(col):
            bit_buffer <<= 1
            if col in adj_list[row]:
                bit_buffer |= 1
            bit_count += 1
            
            if bit_count == 6:
                res += chr(bit_buffer + 63)
                bit_buffer = 0
                bit_count = 0
    
    # 3. Padding
    if bit_count > 0:
        bit_buffer <<= (6 - bit_count)
        res += chr(bit_buffer + 63)
        
    return res

def graph6_to_adj_list(g6_string):
    """
    Decodes a standard Graph6 string back into an adjacency list.
    """
    s = g6_string.strip()
    if not s: return []

    n = 0
    cursor = 0 
    
    # 1. Decode Order N
    if ord(s[0]) == 126: # '~' indicates N >= 63
        b1 = ord(s[1]) - 63
        b2 = ord(s[2]) - 63
        b3 = ord(s[3]) - 63
        n = (b1 << 12) | (b2 << 6) | b3
        cursor = 4
    else:
        n = ord(s[0]) - 63
        cursor = 1
        
    adj = [[] for _ in range(n)]
    
    # 2. Decode Bit Vector
    col = 1
    row = 0
    
    if cursor < len(s):
        current_val = ord(s[cursor]) - 63
    else:
        current_val = 0
        
    bit_pos = 5 
    
    while col < n:
        is_edge = (current_val >> bit_pos) & 1
        
        if is_edge:
            adj[row].append(col)
            adj[col].append(row)
            
        bit_pos -= 1
        if bit_pos < 0:
            cursor += 1
            bit_pos = 5
            if cursor < len(s):
                current_val = ord(s[cursor]) - 63
            else:
                current_val = 0
                
        row += 1
        if row == col:
            col += 1
            row = 0
            
    return adj

def adj_list_to_networkx(adj_list):
    """
    Converts adjacency list to NetworkX graph.
    """
    G = nx.Graph()
    n = len(adj_list)
    G.add_nodes_from(range(n))
    for u in range(n):
        for v in adj_list[u]:
            if u < v:
                G.add_edge(u, v)
    return G

# ----------------------------------------------------------------------
# File & Directory Management
# ----------------------------------------------------------------------

def get_search_directory(k, i, j, graph_class):
    """
    Creates folder path: data/{class}/k{k}/R_{class}_k{k}_i{i}_j{j}
    Example: data/chordal/k0/R_chordal_k0_i3_j3/
    """
    experiment_name = f"R_{graph_class}_k{k}_i{i}_j{j}"
    
    # Yeni Hiyerarşik Yapı: data / graph_class / k{k} / experiment_name
    path = os.path.join(DATA_DIR, graph_class, f"k{k}", experiment_name)
    
    # os.makedirs, aradaki eksik klasörleri (örn: chordal klasörü yoksa) otomatik yaratır.
    os.makedirs(path, exist_ok=True)
    return path

def setup_logging(k, i, j, graph_class):
    """
    Configures Python's built-in logging module to write to 'search.log'
    """
    path = get_search_directory(k, i, j, graph_class)
    log_file = os.path.join(path, "search.log")
    
    # Reset any existing handlers
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format='[%(asctime)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

def save_checkpoint(k, i, j, graph_class, order, graphs, elapsed_time):
    """
    Saves the current state (order, graphs, time) to 'checkpoint.pkl'.
    This allows the program to resume later. 
    """
    path = get_search_directory(k, i, j, graph_class)
    
    pkl_path = os.path.join(path, "checkpoint.pkl")
    state = {
        "order": order,
        "graphs": graphs,
        "elapsed_time": elapsed_time
    }
    
    with open(pkl_path, "wb") as f:
        pickle.dump(state, f)
        
    msg = f"        [CHECKPOINT] Order {order} saved. Graph Count: {len(graphs)}. Total Time: {elapsed_time:.2f}s."
    print(f"{msg}")
    logging.info(msg)

def load_checkpoint(k, i, j, graph_class):
    """
    Attempts to load the last saved state from 'checkpoint.pkl'.
    Returns (order, graphs, elapsed_time) or (None, None, 0.0).
    """
    path = get_search_directory(k, i, j, graph_class)
    pkl_path = os.path.join(path, "checkpoint.pkl")
    
    if os.path.exists(pkl_path):
        try:
            with open(pkl_path, "rb") as f:
                state = pickle.load(f)
            
            loaded_time = state.get("elapsed_time", 0.0)
            
            msg = f"        [CHECKPOINT] Found checkpoint at Order {state['order']}. Previous Time: {loaded_time:.2f}s"
            print(f"{msg}")
            logging.info(msg)
            
            return state["order"], state["graphs"], loaded_time
            
        except Exception as e:
            msg = f"ERROR: Checkpoint corrupted: {e}"
            print(f"{msg}")
            logging.error(msg)
            return None, None, 0.0
    else:
        msg = "        [CHECKPOINT] No checkpoint found, starting fresh."
        print(f"{msg}")
        logging.info(msg) 
        return None, None, 0.0

def delete_checkpoint(k, i, j, graph_class):
    """
    Deletes the checkpoint file after a successful completion.
    """
    path = get_search_directory(k, i, j, graph_class)
    pkl_path = os.path.join(path, "checkpoint.pkl")
    
    if os.path.exists(pkl_path):
        try:
            os.remove(pkl_path)
            msg = "        [CHECKPOINT] Checkpoint file deleted."
            print(f"{msg}")
            logging.info(msg)
        except Exception as e:
            logging.error(f"Could not delete checkpoint: {e}")

def save_subextremal_graphs(k, i, j, graph_class, order, subextremal_graphs, save_g6=True, save_txt=False):
    """
    Exports the current list of graphs to .g6 and/or .txt files for analysis.
    
    Arguments:
    save_g6 -- If True, saves as 'order_{n}_subextremals.g6'
    save_txt -- If True, saves as 'order_{n}_subextremals.txt' (Adjacency lists)
    """
    path = get_search_directory(k, i, j, graph_class)
    saved_files = []
    
    # 1. Save Graph6
    if save_g6:
        g6_filename = f"order_{order}_subextremals.g6"
        g6_path = os.path.join(path, g6_filename)
        with open(g6_path, "w") as f:
            for g in subextremal_graphs:
                f.write(adj_list_to_graph6(g) + "\n")
        saved_files.append(g6_filename)

    # 2. Save Text (Adjacency List)
    if save_txt:
        txt_filename = f"order_{order}_subextremals.txt"
        txt_path = os.path.join(path, txt_filename)
        with open(txt_path, "w") as f:
            for g in subextremal_graphs:
                f.write(str(g) + "\n")
        saved_files.append(txt_filename)
            
    if saved_files:
        msg = f"        [EXPORT] Saved {len(subextremal_graphs)} graphs to {', '.join(saved_files)}"
        print(f"{msg}")
        logging.info(msg)
    
    return saved_files

def save_extremals_graphs(k, i, j, graph_class, extremal_graphs, save_g6=True, save_txt=False):
    """
    Saves the final results in two formats:
    1. .g6 file 
    2. .txt file (Human readable adjacency lists)
    """
    path = get_search_directory(k, i, j, graph_class)
    saved_files = []

    # 1. Save Graph6 Format
    if save_g6:
        filename_g6 = f"R_{graph_class}_k{k}_i{i}_j{j}_extremals.g6"
        file_path_g6 = os.path.join(path, filename_g6)
    
        with open(file_path_g6, "w") as f:
            for g in extremal_graphs:
                f.write(adj_list_to_graph6(g) + "\n")
        saved_files.append(filename_g6)
    # 2. Save Text Format (Adjacency List)
    if save_txt:
        filename_txt = f"R_{graph_class}_k{k}_i{i}_j{j}_extremals.txt"
        file_path_txt = os.path.join(path, filename_txt)
    
        with open(file_path_txt, "w") as f:
            for g in extremal_graphs:
                # Writes the Python list representation of the graph
                f.write(str(g) + "\n")
        saved_files.append(filename_txt)
    
    if saved_files:
        msg = f"        [EXPORT] Saved {len(extremal_graphs)} Extremals Graphs to {', '.join(saved_files)}"
        print(f"{msg}")
        logging.info(msg)

    return file_path_g6

def get_extremal_graph_at_index(k, i, j, graph_class, target_index):
    """
    Locates the extremal graphs file and returns only the specific graph at 'target_index' (As adjacency list).
    """
    search_dir = get_search_directory(k, i, j, graph_class)
    base_name = f"R_{graph_class}_k{k}_i{i}_j{j}_extremals"
    
    g6_path = os.path.join(search_dir, base_name + ".g6")
    txt_path = os.path.join(search_dir, base_name + ".txt")
    
    selected_path = g6_path if os.path.exists(g6_path) else txt_path
    
    if not os.path.exists(selected_path):
        print(f"[ERROR] No file found for these parameters: {selected_path}")
        return None
    
    is_g6 = selected_path.endswith(".g6")

    try:
        with open(selected_path, 'r') as f:
            for line_no, line in enumerate(f, start=1):
                if line_no == target_index:
                    return graph6_to_adj_list(line.strip()) if is_g6 else eval(line.strip())
            print(f"[ERROR] Graph index {target_index} not found in file.")
            return None
    except Exception as e:
        print(f"[ERROR] Error reading graph: {e}")
        return None
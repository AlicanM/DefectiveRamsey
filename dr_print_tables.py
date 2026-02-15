#!/usr/bin/env python3
# dr_print_tables.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Reporting tool for generating result tables.

DESCRIPTION:
    Reads the `defective_ramsey_results.db` SQLite database and formats the 
    data into readable pivot tables using the pandas library.
    It outputs tables to the terminal and can optionally export all generated 
    tables into a single combined CSV file

USAGE:
    1. Configure the `DISPLAY_FORMAT` constant (e.g., "R_COUNT_TIME").
    2. Toggle `EXPORT_CSV = True` to automatically save the tables to a file.
    3. Set the desired output file name in `CSV_FILENAME`.
    4. Modify the `main()` function to select the specific table function 
       (e.g., `print_table_i_vs_j`).
    5. Run directly:
       $ python dr_print_tables.py
"""

import sqlite3
import pandas as pd
import sys
import re
import os

# ==============================================================================
# CONFIGURATION
# ==============================================================================
DB_NAME = "defective_ramsey_results.db"

# ------------------------------------------------------------------------------
# DISPLAY FORMAT OPTIONS
# Select one of the following codes for 'DISPLAY_FORMAT':
#
# "R"            -> Defective Ramsey Number only      Example: "5"
# "R_COUNT"      -> R (Extremal Count)                Example: "5 (12)"
# "TIME"         -> Elapsed Time (seconds)            Example: "125.40s"
# "R_TIME_HMS"   -> R [HH:MM:SS]                      Example: "5 [00:02:05]"
# "R_COUNT_TIME" -> R (Count) [Time in sec]           Example: "5 (12) [125.4s]"
# ------------------------------------------------------------------------------

DISPLAY_FORMAT = "R_COUNT"  # <--- CHANGE THIS to see different formats

EXPORT_CSV = False # <--- Set to True to export tables as CSV file
CSV_FILENAME = "dr_result_tables.csv"  # <--- Filename for CSV export (if EXPORT_CSV is True)

# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def get_connection():
    """Establishes a connection to the SQLite database."""
    if not os.path.exists(DB_NAME):
        print(f"Error: Database '{DB_NAME}' not found.")
        return None
    return sqlite3.connect(DB_NAME)

def seconds_to_hms(seconds):
    """Converts seconds to HH:MM:SS format."""
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}"

def format_cell(row):
    """Formats cell content based on configuration settings."""
    # Ensure to handle potential missing columns or alias mismatches safely
    r = row.get('defective_ramsey_number', '-')
    c = row.get('num_extremal_graphs', 0)
    t = row.get('elapsed_time', 0.0)
    
    if r == -1:
        return f"TIMEOUT [{t:.0f}s]"
    elif r == -2:
        return f"MEM_LIMIT [{t:.0f}s]"

    if DISPLAY_FORMAT == "R":
        return f"{r}"
    
    elif DISPLAY_FORMAT == "R_COUNT":
        return f"{r} ({c})"
    
    elif DISPLAY_FORMAT == "TIME":
        return f"{t:.2f}s"
    
    elif DISPLAY_FORMAT == "R_TIME_HMS":
        return f"{r} [{seconds_to_hms(t)}]"
    
    elif DISPLAY_FORMAT == "R_COUNT_TIME":
        return f"{r} ({c}) [{t:.1f}s]"
        
    return f"{r}"

# ==============================================================================
# TABLE PRINTING FUNCTIONS
# ==============================================================================

def print_table_i_vs_j(graph_class, k, i_range=None, j_range=None):
    """
    For a specific Class and k value:
    Rows: i
    Columns: j
    
    Arguments:
    i_range -- Optional list or range of i values to filter 
    j_range -- Optional list or range of j values to filter
    """
    conn = get_connection()
    if not conn:
        return

    try:
        print(f"\nTABLE: {graph_class} | k={k}")
        print("-" * 60)
        
        # 1. Base Query Construction
        query = "SELECT * FROM results WHERE graph_class = ? AND k_defects = ?"
        params = [graph_class, k]

        # 2. Dynamic SQL Filtering for Ranges
        if i_range is not None:
            placeholders = ','.join(['?'] * len(i_range))
            query += f" AND i_set IN ({placeholders})"
            params.extend(i_range)
        
        if j_range is not None:
            placeholders = ','.join(['?'] * len(j_range))
            query += f" AND j_set IN ({placeholders})"
            params.extend(j_range)

        # 3. Fetch Data
        try:
            subset = pd.read_sql_query(query, conn, params=params)
        except Exception as e:
            print(f"  [!] Database error: {e}")
            return

        if subset.empty:
            print("  [!] No data found for these criteria.")
            return

        # 4. Format
        subset['formatted'] = subset.apply(format_cell, axis=1)
        
        # 5. Pivot
        try:
            pivot_table = subset.pivot(index='i_set', columns='j_set', values='formatted')

            pivot_table.index = pd.MultiIndex.from_tuples([("i", val) for val in pivot_table.index])
            pivot_table.columns = pd.MultiIndex.from_tuples([("j", val) for val in pivot_table.columns])
            pivot_table.index.names = [None, None]
            pivot_table.columns.names = [None, None]

            print(pivot_table.fillna("-").to_string())

            if EXPORT_CSV:
                with open(CSV_FILENAME, 'a') as f:
                    f.write(f"{k}-defective Ramsey numbers in {graph_class} graphs\n")
                    pivot_table.to_csv(f)
                    f.write("\n")

        except Exception as e:
            print(f"  Error creating table: {e}")
            
        print("-" * 60)

    finally:
        # Ensure connection is always closed
        conn.close()

def print_table_alpha_vs_k(i_rule_func, j_rule_func, description, alpha_range=None, k_range=None):
    """
    For K_alpha-free graphs:
    Rows: Alpha
    Columns: k
    
    Arguments:
    alpha_range -- Optional list or range of alpha values
    k_range     -- Optional list or range of k values
    """
    conn = get_connection()
    if not conn:
        return

    try:
        print(f"\nTABLE: K_alpha-free | {description}")
        print(f"(Rows: Alpha, Columns: k)")
        print("-" * 60)

        # 1. Base Query: Fetch only K-free graphs
        query = "SELECT * FROM results WHERE graph_class LIKE 'K%-free'"
        params = []

        # 2. SQL Filtering for k_range
        if k_range is not None:
            placeholders = ','.join(['?'] * len(k_range))
            query += f" AND k_defects IN ({placeholders})"
            params.extend(k_range)
        
        try:
            subset = pd.read_sql_query(query, conn, params=params)
        except Exception as e:
            print(f"  [!] Database error: {e}")
            return

        if subset.empty:
            print("  [!] No K-free graph data found in database.")
            return

        # 3. Extract 'alpha'
        def extract_alpha(class_name):
            match = re.search(r'K(\d+)-free', class_name)
            if match:
                return int(match.group(1))
            return None

        subset['alpha'] = subset['graph_class'].apply(extract_alpha)

        # 4. Dynamic Filtering (Logic applied in Python)
        def matches_rule(row):
            k = row['k_defects']
            target_i = i_rule_func(k)
            target_j = j_rule_func(k)
            return (row['i_set'] == target_i) and (row['j_set'] == target_j)

        subset = subset[subset.apply(matches_rule, axis=1)].copy()
        
        # 5. Alpha Range Filtering
        if alpha_range is not None:
            subset = subset[subset['alpha'].isin(list(alpha_range))]

        if subset.empty:
            print("  [!] No data found matching criteria.")
            return

        # 6. Format and Pivot
        subset['formatted'] = subset.apply(format_cell, axis=1)
        
        try:
            pivot_table = subset.pivot(index='alpha', columns='k_defects', values='formatted')

            pivot_table.index = pd.MultiIndex.from_tuples([("α", val) for val in pivot_table.index])
            pivot_table.columns = pd.MultiIndex.from_tuples([("k", val) for val in pivot_table.columns])
            pivot_table.index.names = [None, None]
            pivot_table.columns.names = [None, None]

            print(pivot_table.fillna("-").to_string())

            if EXPORT_CSV:
                with open(CSV_FILENAME, 'a') as f:
                    f.write(f"{description}\n")
                    pivot_table.to_csv(f)
                    f.write("\n")

        except Exception as e:
            print(f"  Error creating table: {e}")

        print("-" * 60)
        
    finally:
        # Ensure connection is always closed
        conn.close()

def print_table_ka_free_k_vs_j(graph_class, k_range=None, j_range=None):
    """
    Prints a matrix for a FIXED Ka-free graph class (e.g., 'K3-free').
    Constraint: i is always 0. (i=0 implies i >= (a-1)(k+1)+1 for any a>=3)
    
    Structure:
    - Rows: k (defects)
    - Columns: j (target size)
    
    Arguments:
    graph_class -- The specific class string (e.g., "K3-free")
    k_range     -- Optional list/range of k values to filter (Rows)
    j_range     -- Optional list/range of j values to filter (Columns)
    """
    conn = get_connection()
    if not conn:
        return

    try:
        print(f"\nTABLE: {graph_class} (i=0) | k vs j")
        print("-" * 60)

        # 1. Base Query: Specific class and fixed i=0
        query = "SELECT * FROM results WHERE graph_class = ? AND i_set = 0"
        params = [graph_class]

        # 2. Dynamic SQL Filtering for k (Rows)
        if k_range is not None:
            placeholders = ','.join(['?'] * len(k_range))
            query += f" AND k_defects IN ({placeholders})"
            params.extend(k_range)
        
        # 3. Dynamic SQL Filtering for j (Columns)
        if j_range is not None:
            placeholders = ','.join(['?'] * len(j_range))
            query += f" AND j_set IN ({placeholders})"
            params.extend(j_range)

        # 4. Fetch Data
        try:
            subset = pd.read_sql_query(query, conn, params=params)
        except Exception as e:
            print(f"  [!] Database error: {e}")
            return

        if subset.empty:
            print("  [!] No data found for these criteria.")
            return

        # 5. Format Cells (Uses global format_cell function)
        subset['formatted'] = subset.apply(format_cell, axis=1)
        
        # 6. Pivot Table (Index=k, Columns=j)
        try:
            pivot_table = subset.pivot(index='k_defects', columns='j_set', values='formatted')
            pivot_table = pivot_table.sort_index(axis=0).sort_index(axis=1)
            
            pivot_table.index = pd.MultiIndex.from_tuples([("k", val) for val in pivot_table.index])
            pivot_table.columns = pd.MultiIndex.from_tuples([("j", val) for val in pivot_table.columns])
            pivot_table.index.names = [None, None]
            pivot_table.columns.names = [None, None]

            print(pivot_table.fillna("-").to_string())

            if EXPORT_CSV:
                with open(CSV_FILENAME, 'a') as f:
                    f.write(f"k-defective Ramsey numbers in {graph_class} graphs for i >= (a-1)(k+1)+1\n")
                    pivot_table.to_csv(f)
                    f.write("\n")
            
        except Exception as e:
            print(f"  Error creating pivot table: {e}")
            
        print("-" * 60)

    finally:
        # Ensure connection is always closed
        conn.close()

def print_table_dynamic_i_k_vs_j(graph_class, i_rule_func, description, k_range=None, j_range=None):
    """
    Prints a matrix for a specific graph class where i is determined dynamically
    by a formula based on k and j.
    
    Structure:
    - Rows: k (defects)
    - Columns: j (target size)
    
    Arguments:
    graph_class -- The specific class string (e.g., "interval")
    i_rule_func -- A function taking (k, j) and returning the target i value
    description -- Description of the rule for printing/exporting
    k_range     -- Optional list/range of k values to filter (Rows)
    j_range     -- Optional list/range of j values to filter (Columns)
    """
    conn = get_connection()
    if not conn:
        return

    try:
        print(f"\nTABLE: {graph_class} | {description}")
        print(f"(Rows: k, Columns: j)")
        print("-" * 60)

        # 1. Base Query: Specific class
        query = "SELECT * FROM results WHERE graph_class = ?"
        params = [graph_class]

        # 2. Dynamic SQL Filtering for k (Rows)
        if k_range is not None:
            placeholders = ','.join(['?'] * len(k_range))
            query += f" AND k_defects IN ({placeholders})"
            params.extend(k_range)
        
        # 3. Dynamic SQL Filtering for j (Columns)
        if j_range is not None:
            placeholders = ','.join(['?'] * len(j_range))
            query += f" AND j_set IN ({placeholders})"
            params.extend(j_range)

        # 4. Fetch Data
        try:
            subset = pd.read_sql_query(query, conn, params=params)
        except Exception as e:
            print(f"  [!] Database error: {e}")
            return

        if subset.empty:
            print("  [!] No data found for these criteria.")
            return

        # 5. Dynamic Filtering for i based on the formula
        def matches_rule(row):
            k = row['k_defects']
            j = row['j_set']
            target_i = i_rule_func(k, j)
            return row['i_set'] == target_i

        subset = subset[subset.apply(matches_rule, axis=1)].copy()

        if subset.empty:
            print("  [!] No data found matching the i formula criteria.")
            return

        # 6. Format Cells
        subset['formatted'] = subset.apply(format_cell, axis=1)
        
        # 7. Pivot Table (Index=k, Columns=j)
        try:
            pivot_table = subset.pivot(index='k_defects', columns='j_set', values='formatted')
            pivot_table = pivot_table.sort_index(axis=0).sort_index(axis=1)
            
            pivot_table.index = pd.MultiIndex.from_tuples([("k", val) for val in pivot_table.index])
            pivot_table.columns = pd.MultiIndex.from_tuples([("j", val) for val in pivot_table.columns])
            pivot_table.index.names = [None, None]
            pivot_table.columns.names = [None, None]

            print(pivot_table.fillna("-").to_string())

            if EXPORT_CSV:
                with open(CSV_FILENAME, 'a') as f:
                    f.write(f"{graph_class} | {description}\n")
                    pivot_table.to_csv(f)
                    f.write("\n")
            
        except Exception as e:
            print(f"  Error creating pivot table: {e}")
            
        print("-" * 60)

    finally:
        # Ensure connection is always closed
        conn.close()
# ==============================================================================
# MAIN
# ==============================================================================

def main():
    # --- INITIALIZE EXPORT FILE ---
    if EXPORT_CSV:
        # Opening in 'w' mode creates a new file or completely overwrites an existing one.
        with open(CSV_FILENAME, 'w') as f:
            f.write("Defective Ramsey Number Results\n\n")
        print(f"[INFO] Initialized clean export file: {CSV_FILENAME}")
    # ------------------------------

    try:
        for graph_class in ["interval", "unit_interval"]:
            for k in [1, 2, 3, 4]:
                print_table_i_vs_j(graph_class=graph_class, k=k)

        for graph_class in ["K3-free", "K4-free", "K5-free", "K6-free", "K7-free", "K8-free"]:
            print_table_ka_free_k_vs_j(graph_class)
        
        #print_table_i_vs_j(graph_class="interval", k=3)

        # Example usage for Alpha vs K table:
        print_table_alpha_vs_k(
            i_rule_func=lambda k: 0,       # i = 0 (implies i >= (a-1)(k+1)+1)
            j_rule_func=lambda k: k + 2,   # j = k + 2
            description="Rule: j=k+2 for i >= (a-1)(k+1)+1"
        )
        print_table_alpha_vs_k(
            i_rule_func=lambda k: 0,       # i = 0 (implies i >= (a-1)(k+1)+1)
            j_rule_func=lambda k: k + 3,   # j = k + 3
            description="Rule: j=k+3 for i >= (a-1)(k+1)+1"
        )

        print_table_dynamic_i_k_vs_j(
            graph_class="unit_interval",
            i_rule_func=lambda k, j: j,
            description="i = j"
        )
        #print_table_ka_free_k_vs_j(graph_class="K3-free", k_range=range(2, 10))
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
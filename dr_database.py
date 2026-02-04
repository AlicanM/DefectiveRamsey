#!/usr/bin/env python3
# dr_database.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Database persistence layer for Defective Ramsey results.

DESCRIPTION:
    Handles interactions with the SQLite database (`defective_ramsey_results.db`).
    Responsible for initializing the schema, saving discovered Ramsey numbers, 
    and querying existing results to prevent redundant computations.

DATA STRUCTURES:
    - SQLite Table `results`:
      Columns: k_defects (int), i_set (int), j_set (int), graph_class (str),
      defective_ramsey_number (int), num_extremal_graphs (int), etc.

SPECIAL VALUES:
    - defective_ramsey_number = -1: 
      Indicates a TIMEOUT. The run was attempted but reached the time limit. 
      
    - i_set = 0: 
      Used for K_alpha-free graphs. It implies that the target dense set size 'i' 
      is effectively large (i >= (alpha-1)(k+1) + 1). 
"""

import sqlite3
import os
from datetime import datetime
import logging

DB_NAME = "defective_ramsey_results.db"

def init_db():
    """
    Creates the database table if it does not exist.
    """
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Create table to store Defective Ramsey Numbers and metadata
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            k_defects INTEGER,
            i_set INTEGER,
            j_set INTEGER,
            graph_class TEXT,
            defective_ramsey_number INTEGER,
            num_extremal_graphs INTEGER,
            extremal_graphs_file_path TEXT,
            elapsed_time REAL,
            found_date TEXT,
            UNIQUE(k_defects, i_set, j_set, graph_class)
        )
    ''')
    
    conn.commit()
    conn.close()

def save_result(k, i, j, graph_class, def_ramsey_num, num_extremals, file_path, elapsed_time):
    """
    Saves a found Defective Ramsey Number to the database.
    If the record already exists, it updates the existing entry.
    
    Arguments:
    k -- k_max_defects
    i -- i_set size (clique-like)
    j -- j_set size (independent-set-like)
    graph_class -- The class of the graph 
    def_ramsey_num -- The found Defective Ramsey Number (R)
    num_extremals -- The count of extremal graphs of order R-1
    file_path -- The relative path to the .g6 file containing extremal graphs
    elapsed_time -- Total computation time in seconds
    """

    init_db()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
     
    # Check if this result already exists to avoid duplicates
    cursor.execute('''
        SELECT id, defective_ramsey_number FROM results 
        WHERE k_defects=? AND i_set=? AND j_set=? AND graph_class=?
    ''', (k, i, j, graph_class))
    
    data = cursor.fetchone()
    
    if data:
        record_id = data[0]
        existing_def_ram = data[1]

        if existing_def_ram is not None and existing_def_ram > 0 and def_ramsey_num < 0:
            msg = (f"        [DATABASE] PROTECTED: Existing valid result ({existing_def_ram}) will NOT be overwritten by error/timeout ({def_ramsey_num}). Skipping update.")
            print(f"{msg}")
            logging.warning(msg)
            conn.close()
            return
        
        msg = f"        [DATABASE] Record exists (ID: {data[0]}). Updating..."
        print(f"{msg}")
        logging.info(msg)

        cursor.execute('''
            UPDATE results 
            SET defective_ramsey_number=?, 
                num_extremal_graphs=?, 
                extremal_graphs_file_path=?,
                elapsed_time=?, 
                found_date=?
            WHERE id=?
        ''', (def_ramsey_num, num_extremals, file_path, elapsed_time, date_str, data[0]))
    else:
        cursor.execute('''
            INSERT INTO results (
                k_defects, i_set, j_set, graph_class, 
                defective_ramsey_number, num_extremal_graphs, 
                extremal_graphs_file_path, elapsed_time, found_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (k, i, j, graph_class, def_ramsey_num, num_extremals, file_path, elapsed_time, date_str))

        msg = f"        [DATABASE] New result saved: R^{graph_class}_{k}({i},{j}) = {def_ramsey_num}."
        print(f"{msg}")
        logging.info(msg)
        
    conn.commit()
    conn.close()

def get_existing_result(k, i, j, graph_class):
    """
    Retrieves the result metadata if it was already calculated.
    
    Returns:
        tuple: (defective_ramsey_number, num_extremal_graphs, extremal_graphs_file_path)
        None: If not found.
    """
    if not os.path.exists(DB_NAME):
        return None
        
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT defective_ramsey_number, num_extremal_graphs, extremal_graphs_file_path, elapsed_time 
        FROM results 
        WHERE k_defects=? AND i_set=? AND j_set=? AND graph_class=?
    ''', (k, i, j, graph_class))
    data = cursor.fetchone()
    conn.close()
    
    if data:
        # Returns (defective_ramsey_number, extremal_count, extremals_file_path)
        return data
    return None
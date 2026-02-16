# Defective Ramsey Number Search Engine

**Author:** Ali Can Milani  
**Date:** January 2026

This repository contains a Python framework for computing **Defective Ramsey Numbers** `R^G_k(i, j)` and generating their extremal graphs within various graph classes.

This project implements a modified version of the generation algorithm ("Algorithm 1") described in the paper **"Defective Ramsey Numbers and Defective Cocolorings in Some Subclasses of Perfect Graphs"** by Demirci, Ekim, & Yıldız (2023).

This work expands upon the codebase found at: [https://github.com/yunusdemirci/DefectiveRamsey](https://github.com/yunusdemirci/DefectiveRamsey)

## Theoretical Background

The **Defective Ramsey Number** `R^G_k(i, j)` is defined as the smallest integer `n` such that every graph of order `n` belonging to a graph class `G` contains either:

1. A **k-dense i-set**: A set of `i` vertices where each vertex is non-adjacent to at most `k` other vertices in the set.
2. A **k-sparse j-set**: A set of `j` vertices where each vertex is adjacent to at most `k` other vertices in the set.

This software automates the search for these numbers by incrementally generating "sub-extremal" graphs (graphs that avoid these structures) until no such graph can be formed.

## Supported Graph Classes

The engine supports incremental recognition and generation for the following classes:

* **All Graphs** (`all`)
* **Perfect Graphs** (`perfect`)
* **Bipartite Graphs** (`bipartite`)
* **Chordal Graphs** (`chordal`)
* **Interval Graphs** (`interval`)
* **Unit Interval Graphs** (`unit_interval`)
* **K_alpha-free Graphs** (e.g., `K3-free`, `K4-free`...)

## Features

* **Multithreaded Batch Processing:** Run dozens of experiments simultaneously using a thread pool with a real-time CLI dashboard.
* **State Persistence (Checkpoints):** Long-running searches automatically save their state (`checkpoint.pkl`). If interrupted, they resume exactly where they left off.
* **Database Integration:** All results (R numbers, counts, timing) are stored in a SQLite database (`defective_ramsey_results.db`) to prevent redundant computations and facilitate reporting.
* **Analysis Tools:** Includes scripts for generating result tables and visualizing extremal graphs.

## Database & Special Values

The project stores all results in `defective_ramsey_results.db`. While most fields are self-explanatory, two values have special algorithmic meanings:

* **`defective_ramsey_number = -1`**:
    Indicates a **TIMEOUT**. The experiment exceeded the specified time limit.

* **`i_set = 0`**:
    Specific to **$K_\alpha$-free graphs**. This flag is used when the target parameter $i$ satisfies the condition:
    $$i \ge (\alpha - 1)(k + 1) + 1$$
    In this range, a $k$-dense set of size $i$ is forbidden in $K_\alpha$-free graphs. Therefore, the search for such sets is mathematically redundant and disabled.

## Installation

### System Requirements

Because this project uses pynauty (a C-extension), it requires a Unix-like environment with a C compiler.

* Linux / macOS: Supported natively.
* Windows: You must use WSL (Windows Subsystem for Linux).

### Prerequisites

* Python 3.8+
* For WSL/Linux Users: To view interactive graphs using `dr_plot_graph.py`:

  ```bash
  sudo apt update
  sudo apt install python3-tk
* The following Python packages:

    ```bash
    pip install networkx matplotlib pandas pynauty
    ```

## Usage

### 1. Single Execution

To compute a specific Defective Ramsey number manually via the command line:

```bash
python defective_ramsey_run.py -k 1 -i 4 -j 8 -c perfect --timeout 3600

```

**Arguments:**

* `-k`: Maximum defects allowed.
* `-i`: Target size for the k-dense set.
* `-j`: Target size for the k-sparse set.
* `-c` / `--class`: Graph class (`perfect`, `chordal`, `bipartite`, `interval`, `unit_interval`, `Kα-free`).
* `--timeout`: (Optional) Stop execution after N seconds.
* `--reset`: (Flag) Ignore existing database records and checkpoints; start fresh.
* `--save-subextremals`: (Flag) Save all intermediate graphs (order 1 to R-1) to `.g6` files.

### 2. Batch Execution

To run a large set of experiments (e.g., verifying a conjecture across multiple parameters):

1. Open `defective_ramsey_batch_run.py`.
2. Edit the `generate_tasks()` function to define your list of experiments.
3. Set `MAX_WORKERS` to match your CPU capabilities.
4. Run:

```bash
python defective_ramsey_batch_run.py
```

This will display a live dashboard showing the progress of every active thread.

### 3. Reporting and Tables

To view the results stored in the database formatted as tables:

```bash
python dr_print_tables.py
```

*Configuration:* Edit the `DISPLAY_FORMAT` variable in `dr_print_tables.py` to change how cells are rendered (e.g., show Time, Count, or just R value).

### 4. Visualization

To visualize a specific extremal graph found during a search:

1. Open `dr_plot_graph.py`.
2. Set the `k, i, j, graph_class` variables in the `main()` function.
3. Run:

```bash
python dr_plot_graph.py
```

## File Structure

* **`defective_ramsey_batch_run.py`**: Manager for parallel execution of multiple experiments.
* **`defective_ramsey_run.py`**: CLI entry point for a single search experiment.
* **`dr_engine.py`**: The core logic. Contains graph class recognizers, defective set checkers (k-sparse/dense), and the graph generation algorithms.
* **`dr_database.py`**: Handles SQLite database operations (save/load/query).
* **`defective_ramsey_results.db`**: SQLite database where all search results and execution times are persistently stored.
* **`dr_utils.py`**: Utilities for file I/O, Graph6 conversion, and checkpointing.
* **`dr_print_tables.py`**: Generates readable tables from the database.
* **`dr_plot_graph.py`**: Visualization tool using NetworkX.
* **`dr_containing_graphs.py`**: Analytical tool to generate graphs *containing* specific structures (supergraph analysis).
* **`data/`**: Directory where all output files (checkpoints, logs, `.g6` files) are stored, organized by class and parameters.

## References

1. **Primary Research:**
    Demirci, Y. E., Ekim, T., & Yıldız, M. A. (2023). *Defective Ramsey Numbers and Defective Cocolorings in Some Subclasses of Perfect Graphs*. Graphs and Combinatorics, 39:18. [DOI: 10.1007/s00373-023-02612-4](https://doi.org/10.1007/s00373-023-02612-4)

2. **Nauty & Pynauty:**

    McKay, B. D., & Piperno, A. (2014). Practical graph isomorphism, II. Journal of Symbolic Computation, 60, 94-112.

    Pynauty: [https://github.com/pdobsan/pynauty](https://github.com/pdobsan/pynauty)

3. **Original Repository:**
    This work expands upon the codebase found at: [https://github.com/yunusdemirci/DefectiveRamsey](https://github.com/yunusdemirci/DefectiveRamsey)

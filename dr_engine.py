#!/usr/bin/env python3
# dr_engine.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Core computational engine for Defective Ramsey Number generation.

DESCRIPTION:
    This module implements the graph generation and recognition logic.
    It includes:
    1. Graph Class Recognition (Incremental checks for various classes).
    2. Defective Set Detection (k-sparse and k-dense sets).
    3. Graph Generation (Constructing order n+1 from order n sub-extremal graphs).
    4. Canonical Labeling (Isomorphism filtering) via `pynauty`.
    
    This implementation is based on 'Algorithm 1' from Demirci et al. (2023), 
    but includes some modifications.

USAGE:
    Imported by `defective_ramsey_run.py`. The main entry point is the
    `find_unique_extremals` generator function.

DATA STRUCTURES:
    - **Graph Representation (Adjacency List):**
      Graphs are represented as a list of lists of integers.
      - `G` is a list where `len(G)` is the number of vertices (Order).
      - `G[u]` is a sorted list of neighbors of vertex `u`.
      - Vertices are indexed from `0` to `n-1`.
      
      Example (Triangle C3):
      [[1, 2], [0, 2], [0, 1]]

REFERENCES:
    Implements the generation algorithm described in the paper:
    Demirci, Y. E., Ekim, T., & Yıldız, M. A. (2023). Defective Ramsey Numbers and Defective Cocolorings in Some Subclasses of Perfect Graphs.
    
    This work expands upon the codebase found at: 
    https://github.com/yunusdemirci/DefectiveRamsey
"""

import itertools
import collections
import time
import pynauty

# --- GLOBAL PROFILER STATS ---
# Tracks cumulative time in seconds across the entire session.
TIMING_STATS = {
    "generation": 0.0,
    "recognition": 0.0,
    "defective_set_search": 0.0
}

# ----------------------------------------------------------------------
#  Predicates 
# ----------------------------------------------------------------------

def is_k_sparse(graph, vertex_subset, k_max_defects):
    """
    Return True if 'vertex_subset' induces a graph with max degree <= k_max_defects.
    (Used for finding defective independent sets).
    """
    for vertex in vertex_subset:
        degree_in_subset = 0
        for neighbor in graph[vertex]:
            if neighbor in vertex_subset:
                degree_in_subset += 1
                if degree_in_subset > k_max_defects:
                    return False
    return True

def is_k_dense(graph, vertex_subset, k_max_defects):
    """
    Return True if 'vertex_subset' induces a graph where each vertex is 
    non-adjacent to at most 'k_max_defects' other vertices in the subset.
    (Used for finding defective cliques).
    """
    for vertex in vertex_subset:
        missed_edges = 0
        for potential_neighbor in vertex_subset:
            if potential_neighbor != vertex and potential_neighbor not in graph[vertex]:
                missed_edges += 1
                if missed_edges > k_max_defects:
                    return False
    return True

def powerset(iterable):
    """Yield all subsets of given finite iterable.

    Based on code from itertools docs.

    Arguments:
    iterable -- finite iterable
      We yield all subsets of the set of all items yielded by iterable.

    >>> sorted(list(powerset([1,2,3])))
    [(), (1,), (1, 2), (1, 2, 3), (1, 3), (2,), (2, 3), (3,)]

    """
    s = list(iterable)
    return itertools.chain.from_iterable( itertools.combinations(s, r)
        for r in range(len(s)+1) )

def find_all_defective_sets(graph, target_subset_size, k_max_defects, check_dense):
    """
    Finds all subsets of 'target_subset_size' that satisfies the k-defect condition.
    Returns:
        list of tuples -- Each tuple is a subset of vertices satisfying the condition.
    """
    num_vertices = len(graph)
    defective_sets = []
    for subset in itertools.combinations(range(num_vertices), target_subset_size):
        if check_dense:
            if is_k_dense(graph, subset, k_max_defects):
                defective_sets.append(subset)
        else:
            if is_k_sparse(graph, subset, k_max_defects):
                defective_sets.append(subset)
    return defective_sets

def has_defective_set_incremental(graph, target_subset_size, k_max_defects, check_dense):
    """
    Check if the graph contains a defective set of 'target_subset_size' 
    (that specifically includes the last added vertex at index n-1).
    
    Assuming the subgraph G[0..n-2] does not contain such a set.

    Returns:
        (bool, tuple/None): 
            - (True, subset) if such a set exists.
            - (False, None) if no such set exists.
    
    Arguments:
    graph -- Adjacency list
    target_subset_size -- Size of the set we are looking for (i or j)
    k_max_defects -- The 'k' in Ramsey numbers R_k(i, j)
    check_dense -- Boolean: If True checks for Dense Sets, 
                            If False checks for Sparse Sets.
    """
    num_vertices = len(graph)
    if target_subset_size < 1 or target_subset_size > num_vertices:
        return False, None

    # The vertex we just added is always at index (num_vertices - 1)
    last_vertex_index = num_vertices - 1
    
    # We need to choose (size - 1) more vertices from the remaining graph
    needed_count = target_subset_size - 1
    
    for combination in itertools.combinations(range(last_vertex_index), needed_count):
        # Create the full subset tuple: existing combination + the new vertex
        current_subset = combination + (last_vertex_index,)
        
        if check_dense:
            if is_k_dense(graph, current_subset, k_max_defects):
                return True, current_subset
        else:
            if is_k_sparse(graph, current_subset, k_max_defects):
                return True, current_subset
                
    return False, None

def get_maximal_cliques(graph, peo_ordering):
    """
    Finds all maximal cliques in a Chordal graph using its Perfect Elimination Ordering (PEO).
    """
    pos = {v: i for i, v in enumerate(peo_ordering)}
    cliques = []
    
    # In a chordal graph with PEO v1...vn, every maximal clique is formed by 
    # {vi} union {neighbors of vi appearing after vi in PEO}.
    for v in peo_ordering:
        later_neighbors = [u for u in graph[v] if pos[u] > pos[v]]
        new_clique = set(later_neighbors)
        new_clique.add(v)
        cliques.append(new_clique)

    # Filter to keep only sets that are not subsets of others (inclusion-maximal)
    cliques.sort(key=len, reverse=True)
    maximal_cliques = []
    for c in cliques:
        is_subset = False
        for existing in maximal_cliques:
            if c.issubset(existing):
                is_subset = True
                break
        if not is_subset:
            maximal_cliques.append(list(c))
            
    return maximal_cliques

def get_max_degree(graph):
    """
    Returns the maximum degree in the graph.
    Returns a tuple: (max_degree, vertex_index)
    """
    if not graph: return 0, -1
    
    max_degree = -1
    max_vertex = -1
    
    for v, neighbors in enumerate(graph):
        deg = len(neighbors)
        if deg > max_degree:
            max_degree = deg
            max_vertex = v
            
    return max_degree, max_vertex

def get_non_neighbors(graph, vertex):
    """
    Returns a list of vertices that are NOT neighbors of the given vertex.
    """
    n = len(graph)
    # Set of all vertices in the graph
    all_vertices = set(range(n))
    
    # Set of neighbors for the target vertex
    neighbors = set(graph[vertex])
    
    # Subtract neighbors and the vertex itself from all vertices
    non_neighbors = all_vertices - neighbors - {vertex}
    
    return list(non_neighbors)

def unique_iso_nauty(graphs_generator):
    """
    Yields unique graphs using Nauty Canonical Labeling for O(1) lookups.
    """
    # A Set to store the unique binary strings (Certificates)
    seen_certificates = set()

    for adj_list in graphs_generator:
        n = len(adj_list)
        
        # 1. Convert Adjacency List to Nauty format
        # Pynauty expects a dictionary: {vertex_id: [list_of_neighbors]}
        adj_dict = {i: neighbors for i, neighbors in enumerate(adj_list)}
        
        # 2. Create the Nauty Graph Object
        # 'number_of_vertices' is required.
        g = pynauty.Graph(number_of_vertices=n, directed=False, adjacency_dict=adj_dict)
        
        # 3. Get the Canonical Certificate
        # This returns a bytes object representing the canonical form
        cert = pynauty.certificate(g)
        
        # 4. O(1) Lookup
        if cert not in seen_certificates:
            seen_certificates.add(cert)
            yield adj_list

# ----------------------------------------------------------------------
# Lexicographic BFS
# ----------------------------------------------------------------------

def lbfs_plus(graph, tie_breaker_ordering=None):
    """
    Perform Lexicographic BFS (LexBFS) with tie-breaking.
    
    Arguments:
    graph -- Adjacency list representation of the graph.
    tie_breaker_ordering -- (Optional) A list of vertices defining a priority 
                            to break ties when labels are identical.
                            
    Returns:
    list -- A linear ordering of vertices (PEO if the graph is Chordal).
    """
    num_vertices = len(graph)
    
    # Vertex labels are lists of integers. We append older generation indices to the end.
    # Initially, all labels are empty lists.
    vertex_labels = [[] for _ in range(num_vertices)] 
    
    unnumbered_vertices = set(range(num_vertices))
    final_ordering = []

    # Pre-compute tie breaker positions for O(1) lookup speed
    tie_breaker_rank = {}
    if tie_breaker_ordering:
        tie_breaker_rank = {vertex: rank for rank, vertex in enumerate(tie_breaker_ordering)}

    # Loop from n down to 1
    for i in range(num_vertices, 0, -1):
        # We need to pick an unnumbered vertex with the lexicographically largest label.
        
        candidates = list(unnumbered_vertices)
        
        # 1. Find the max label value among current candidates
        max_label_value = max((vertex_labels[u] for u in candidates), default=[])
        
        # 2. Identify all candidates that share this max label
        best_candidates = [u for u in candidates if vertex_labels[u] == max_label_value]
        
        # 3. Break ties if necessary
        selected_vertex = -1
        if len(best_candidates) > 1 and tie_breaker_ordering:
            # Pick the vertex that appears LATEST in the tie_breaker_ordering
            selected_vertex = max(best_candidates, key=lambda x: tie_breaker_rank.get(x, -1))
        else:
            # Default tie-break: pick the first one
            selected_vertex = best_candidates[0]

        final_ordering.append(selected_vertex)
        unnumbered_vertices.remove(selected_vertex)

        # Update labels of remaining unnumbered neighbors
        for neighbor in graph[selected_vertex]:
            if neighbor in unnumbered_vertices:
                vertex_labels[neighbor].append(i)
                
    return final_ordering

def lbfs_star(graph, sigma_plus_ordering, sigma_pp_ordering):
    """
    LBFS* algorithm used for Interval Graph recognition.
    Based on the Corneil, Olariu, Stewart algorithm.
    
    Arguments:
    graph -- Adjacency list.
    sigma_plus_ordering -- An ordering from a previous LexBFS sweep.
    sigma_pp_ordering -- An ordering from a second previous LexBFS sweep.
    
    Returns:
    list -- A specific vertex ordering used to check the "Umbrella-Free" property.
    """
    num_vertices = len(graph)
    final_ordering = []
    partitions = [set(range(num_vertices))]

    # Pre-computation for tie-breaking rules 
    pos_plus = {v: i for i, v in enumerate(sigma_plus_ordering)}
    pos_pp   = {v: i for i, v in enumerate(sigma_pp_ordering)}

    def get_rightmost_neighbor_index(vertex, pos_map):
        # Max position among neighbors AND the vertex itself
        indices = [pos_map[u] for u in graph[vertex]]
        indices.append(pos_map[vertex])
        return max(indices)

    # i_plus[v] and i_pp[v]
    index_plus = {v: get_rightmost_neighbor_index(v, pos_plus) for v in range(num_vertices)}
    index_pp   = {v: get_rightmost_neighbor_index(v, pos_pp)   for v in range(num_vertices)}

    # Initialize Sets A and B and their Inverses for Linear Time Updates
    # A[v] = {z in N(v) | pos+(z) < pos+(v) and i+(z) > pos+(v)}
    # B[v] = {z in N(v) | pos++(z) < pos++(v) and i++(z) > pos++(v)}
    
    set_A = collections.defaultdict(set)
    set_B = collections.defaultdict(set)
    
    # Inverted lists to quickly update A and B when a vertex 'z' is removed
    inv_A = collections.defaultdict(list) # z -> list of v where z in A[v]
    inv_B = collections.defaultdict(list) # z -> list of v where z in B[v]
    
    for v in range(num_vertices):
        for z in graph[v]:
            # Check condition for Set A
            if pos_plus[z] < pos_plus[v] and index_plus[z] > pos_plus[v]:
                set_A[v].add(z)
                inv_A[z].append(v)
            
            # Check condition for Set B
            if pos_pp[z] < pos_pp[v] and index_pp[z] > pos_pp[v]:
                set_B[v].add(z)
                inv_B[z].append(v)

    # --- Main Loop (O(n)) ---
    
    for step in range(num_vertices):
        # 1. Select Pivot from current slice
        slice_idx = 0
        while not partitions[slice_idx]:
            slice_idx += 1
        current_slice = partitions[slice_idx]

        pivot_vertex = -1
        
        if len(current_slice) == 1:
            pivot_vertex = list(current_slice)[0]
        else:
            # LBFS* TIE-BREAKING LOGIC  
            # Candidates alpha and beta
            alpha = max(current_slice, key=lambda x: pos_plus[x])
            beta  = max(current_slice, key=lambda x: pos_pp[x])

            # Check Flying Conditions
            alpha_flies = (index_plus[alpha] > pos_plus[alpha])
            beta_flies  = (index_pp[beta] > pos_pp[beta])
            
            # --- The 4 Rules of LBFS* ---
            if alpha_flies:
                # Rule 1: alpha flies -> choose beta
                pivot_vertex = beta
            elif beta_flies:
                # Rule 2: beta flies -> choose alpha
                pivot_vertex = alpha
            elif len(set_B[beta]) == 0 or len(set_A[alpha]) > 0:
                # Rule 3: B_beta is empty OR A_alpha is not empty -> choose beta
                pivot_vertex = beta
            else:
                # Rule 4: Complex logic
                # We need to check if ANY 'y' in B[beta] satisfies the condition.                
                y = next(iter(set_B[beta])) # Pick arbitrary element               
                if index_plus[y] == pos_plus[alpha]:
                    pivot_vertex = beta
                else:
                    pivot_vertex = alpha

        # Remove pivot from slice and add to ordering
        current_slice.remove(pivot_vertex)
        final_ordering.append(pivot_vertex)

        # Update of Sets A and B 
        # When 'pivot_vertex' becomes numbered, it must be removed from all A_v and B_v sets
        # using the pre-calculated inverse lists.
        
        for v in inv_A[pivot_vertex]:
            if pivot_vertex in set_A[v]:
                set_A[v].remove(pivot_vertex)
                
        for v in inv_B[pivot_vertex]:
            if pivot_vertex in set_B[v]:
                set_B[v].remove(pivot_vertex)

        # Partition Refinement 
        pivot_neighbors = set(graph[pivot_vertex])
        partition_updates = {} 
        
        for idx, partition_set in enumerate(partitions):
            intersection = partition_set.intersection(pivot_neighbors)
            if intersection and len(intersection) < len(partition_set):
                difference = partition_set - intersection
                partition_updates[idx] = (intersection, difference)
        
        for idx in sorted(partition_updates.keys(), reverse=True):
            inters, diff = partition_updates[idx]
            partitions[idx] = diff
            partitions.insert(idx, inters)

    return final_ordering

# ----------------------------------------------------------------------
# Class Recognition (Incremental Checks)
# ----------------------------------------------------------------------

def is_bipartite_incremental(graph):
    """
    Check if the graph is Bipartite, assuming G[0..n-2] is already bipartite.
    Checks for odd cycles in the component of the last added vertex.
    """
    num_vertices = len(graph)
    if num_vertices < 3:
        return True
        
    last_vertex = num_vertices - 1
    colors = [-1] * num_vertices
    colors[last_vertex] = 0
    
    queue = [last_vertex]
    while queue:
        u = queue.pop(0)
        for v in graph[u]:
            if colors[v] == colors[u]:
                return False # Odd cycle detected
            elif colors[v] == -1:
                colors[v] = 1 - colors[u]
                queue.append(v)
    return True

def is_perfect_incremental(graph):
    """
    Check if graph is Perfect using the Strong Perfect Graph Theorem logic.
    
    Checks for induced odd cycles (holes) and odd anti-cycles (anti-holes) 
    of length >= 5 that include the last vertex.
    """
    g=graph
    def _is_cycle_with_last(g, s):
        n=len(g)
        if n<3:
            return False
        sliste=list(s)
        t=len(sliste)
        colorarr = [-1] * (n)
        colorarr[sliste[0]] = 0
        p=1
        queue = []
        queue.append(sliste[0])
        while queue:
            u = queue.pop()
            w=[]
            w=[x for x in g[u] if x in s]
            if len(w)!=2:
                return False
            for v in w:
                if colorarr[v] == -1:
                    colorarr[v]=0
                    p=p+1
                    queue.append(v)
        if p==t:
            return True
        return False
    
    def _is_cycle_complement_with_last(g,s):
        newg=[]
        n=len(g)
        for i in range(n):
            newg.append([x for x in range(n) if (x not in g[i] and x!=i)])
        return _is_cycle_with_last(newg,s)

    n=len(g)
    if n < 5:
        return True
    
    for m in range(5, n+1, 2):
            for vset in itertools.combinations(range(n-1), m-1):
                s = vset + (n-1,)
                if _is_cycle_with_last(g,s):
                    return False
                if _is_cycle_complement_with_last(g,s):
                    return False
    return True
    
def is_interval(graph):
    """
    Check if graph is Interval using the 6-sweep LBFS algorithm from the Corneil, Olariu, Stewart paper.
    """
    # 1. Generate 5 sweeps to get stable tie-breakers
    pi_prime    = lbfs_plus(graph)
    pi          = lbfs_plus(graph, tie_breaker_ordering=pi_prime)    
    sigma       = lbfs_plus(graph, tie_breaker_ordering=pi)
    sigma_plus  = lbfs_plus(graph, tie_breaker_ordering=sigma)
    sigma_pp    = lbfs_plus(graph, tie_breaker_ordering=sigma_plus)
    
    # 2. Final sweep with LBFS*
    sigma_star  = lbfs_star(graph, sigma_plus, sigma_pp)

    # 3. Check Umbrella-Free Condition (I-ordering check)
    position = {vertex: index for index, vertex in enumerate(sigma_star)}
    
    for u in sigma_star:
        # Find the neighbor of u that appears last in the ordering
        max_pos = -1
        w = -1 # The rightmost neighbor
        
        for neighbor in graph[u]:
            if position[neighbor] > max_pos:
                max_pos = position[neighbor]
                w = neighbor
        
        # If u has a neighbor to its right (w)
        if max_pos > position[u]:
            # All vertices strictly between u and w must be neighbors of u
            for index in range(position[u] + 1, max_pos):
                v = sigma_star[index]
                if v not in graph[u]:
                    # Condition failed: v is "under the umbrella" of edge u-w but not connected to u
                    return False
    return True

def is_unit_interval(graph):
    """
    Check if graph is Unit Interval using 3-sweep LBFS and Neighborhood Condition.
    """
    sigma       = lbfs_plus(graph)
    sigma_plus  = lbfs_plus(graph, tie_breaker_ordering=sigma)
    sigma_pp    = lbfs_plus(graph, tie_breaker_ordering=sigma_plus)

    # Check Neighborhood Condition on sigma_pp ordering
    # (The closed neighborhood of every vertex must be consecutive in the ordering)
    ordering = sigma_pp
    position = {vertex: index for index, vertex in enumerate(ordering)}
    
    for vertex in ordering:
        # Identify indices of all neighbors + vertex itself
        indices = [position[neighbor] for neighbor in graph[vertex]]
        indices.append(position[vertex])
        
        if not indices: continue
            
        min_idx = min(indices)
        max_idx = max(indices)
        count = len(indices)
        
        # If max - min + 1 == count, it means indices are contiguous (no gaps)
        if (max_idx - min_idx + 1) != count:
            return False
            
    return True

def is_clique_free_incremental(graph, alpha):
    """
    Check if the graph contains a clique of size 'alpha' (K_alpha)
    involving the last vertex.

    Assumes G[0..n-2] is K_alpha-free.
    """

    return not has_defective_set_incremental(graph, alpha, 0, check_dense=True)[0]

def does_belong_graph_class_incremental(graph, graph_class):
    """
    Dispatcher to check if 'graph' satisfies the properties of 'graph_class'.
    """
    if graph_class == "all":
        return True
    
    elif graph_class == "bipartite": 
        return is_bipartite_incremental(graph)
        
    elif graph_class == "chordal":
        # The generator ensures chordality
        return True
        
    elif graph_class == "interval":
        return is_interval(graph)
        
    elif graph_class == "unit_interval": 
        return is_unit_interval(graph)

    elif graph_class == "perfect": 
        return is_perfect_incremental(graph)
        
    elif graph_class.startswith("K") and graph_class.endswith("-free"):
        # The generator ensures K_alpha-freeness
        return True    # is_clique_free_incremental(graph, int(graph_class.split("K")[1].split("-")[0]))


    return True

# ----------------------------------------------------------------------
# Search Logic & Generators
# ----------------------------------------------------------------------

def generate_next_order_general(previous_graphs, current_order, timeout_check):
    """
    Generation for general graphs.
    Connects the new vertex to ALL possible subsets of the previous graph.
    """
    
    for old_graph in previous_graphs:
        for neighbor_subset in powerset(range(current_order - 1)):
            t_start = time.time() 
            if timeout_check(): return
            
            new_graph = old_graph + [list(neighbor_subset)]
            for v in neighbor_subset:
                new_graph[v] = new_graph[v] + [current_order-1]

            TIMING_STATS["generation"] += (time.time() - t_start)    
            yield new_graph

def generate_next_order_chordal(previous_graphs, current_order, timeout_check):
    """
    Generation for Chordal graphs.
    To maintain chordality, a new vertex must be connected to a subset of an existing clique.
    """
   
    for old_graph in previous_graphs:
        t_start = time.time() 

        # Get PEO (Reverse the LBFS output to get elimination order)
        peo = lbfs_plus(old_graph)[::-1]
        
        # Find maximal cliques
        max_cliques = get_maximal_cliques(old_graph, peo)
        
        TIMING_STATS["generation"] += (time.time() - t_start) 

        for clique in max_cliques:            
            for neighbor_subset in powerset(clique):
                t_start = time.time() 

                if timeout_check(): return
                
                new_graph = old_graph + [list(neighbor_subset)]
                for v in neighbor_subset:
                    new_graph[v] = new_graph[v] + [current_order-1]
                
                TIMING_STATS["generation"] += (time.time() - t_start)    
                yield new_graph

def generate_next_order_ka_free(previous_graphs, current_order, a_size, timeout_check):
    """
    Generation for K_a-free graphs.
    Skips connecting to any subset that already contains a K_{a-1}.
    """    
    for old_graph in previous_graphs:
        cliques_cache = []
        
        for neighbor_subset in powerset(range(current_order-1)):
            t_start = time.time()
            
            if timeout_check(): return

            # Check if this neighbor_subset contains any K_{a-1}
            if len(neighbor_subset) >= a_size - 1:
                clique_found = False

                # If neighbor_subset is a superset of a known K_{a-1}, skip it.
                for clique_subset in cliques_cache:
                    if set(clique_subset).issubset(set(neighbor_subset)):
                        clique_found = True
                        break
                if clique_found: continue

                # Iterate over all combinations of size a-1 within the current neighbor subset
                for potential_clique in itertools.combinations(neighbor_subset, a_size - 1):
                    
                    # Check if potential_clique is a clique in old_graph
                    if is_k_dense(old_graph, potential_clique, 0):
                        clique_found = True
                        cliques_cache.append(potential_clique)
                        break 
                
                if clique_found: continue

            new_graph = old_graph + [list(neighbor_subset)]
            for v in neighbor_subset:
                new_graph[v] = new_graph[v] + [current_order-1]

            TIMING_STATS["generation"] += (time.time() - t_start)    
            yield new_graph

def find_unique_extremals(k_max_defects, i_target_size, j_target_size, 
                         graph_class, current_order, subextremal_graphs, 
                         time_start=None, timeout=None):
    """
    Generates extremal/subextremal graphs of 'current_order' using subextremal_graphs of 'current_order-1'.
    """
    
    # Lambda for easier timeout checking in generators
    def check_timeout():
        return timeout is not None and (time.time() - time_start) > timeout

    # Select Generation Strategy
    potential_extremals = None
    
    if graph_class in ["chordal", "interval", "unit_interval"]:
        potential_extremals = generate_next_order_chordal(subextremal_graphs, current_order, check_timeout)

    elif graph_class.startswith("K") and graph_class.endswith("-free"):
        a_size = int(graph_class.split("K")[1].split("-")[0])
        potential_extremals = generate_next_order_ka_free(subextremal_graphs, current_order, a_size, check_timeout)
        
    else: 
        potential_extremals = generate_next_order_general(subextremal_graphs, current_order, check_timeout)

    # A generator that checks graph class membership and defective sets
    def find_extremals():
        for graph in potential_extremals:

            # Graph Class Recognition
            t_start_class = time.time()
            is_valid_class = does_belong_graph_class_incremental(graph, graph_class)
            TIMING_STATS["recognition"] += (time.time() - t_start_class)
            
            if not is_valid_class:
                continue

            # Search for Defective Sets
            t_start_sets = time.time()

            # Check for k-dense i-set
            if (i_target_size > 0): # In Ka-free graphs, for large i, dense sets are impossible. (i=0 implies large i)  
                found_dense_set, _ = has_defective_set_incremental(graph, i_target_size, k_max_defects, check_dense=True)
                if found_dense_set: 
                    TIMING_STATS["defective_set_search"] += (time.time() - t_start_sets)
                    continue 

            # Check for k-sparse j-set
            found_sparse_set, _ = has_defective_set_incremental(graph, j_target_size, k_max_defects, check_dense=False)
            if found_sparse_set: 
                TIMING_STATS["defective_set_search"] += (time.time() - t_start_sets)
                continue
            
            TIMING_STATS["defective_set_search"] += (time.time() - t_start_sets)
            yield graph

    # Isomorphism Check
    return unique_iso_nauty(find_extremals())

def defective_ramsey_numbers(k_max_defects, i_target_size, j_target_size, graph_class, timeout=None):
    """
   Finds the Defective Ramsey Number and Its Extremal Graphs.
    """
    start_time = time.time()
    
    # Initialize Order 1 
    current_extremals = [[[]]]  # Graph of order 1 with no edges

    # Loop upwards
    for current_order in itertools.count(2):
        next_extremals = list(find_unique_extremals(k_max_defects, i_target_size, j_target_size, 
                                        graph_class, current_order, current_extremals, 
                                        start_time, timeout))
        
        elapsed = time.time() - start_time
        if timeout and elapsed > timeout:
            return -1, None, elapsed
        
        if len(next_extremals) == 0:
            # Ramsey number reached!
            return current_order, current_extremals, elapsed

#!/usr/bin/env python3
# dr_containing_graphs.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Analytical tool for exploring supergraphs of extremal structures.

Unlike the main search engine which looks for graphs *avoiding* defective sets,
this script generates graphs of order `current_order` that *contain* specific
defective sets found in `subextremal_graphs`.

This is primarily used for theoretical analysis to understand why a Ramsey 
condition is met or to visualize specific induced subgraphs.
"""

import time
import dr_engine
from dr_plot_graph import plot_highlight_subset
import dr_utils

def get_subset_max_degree(graph, subset):
    """
    Calculates the maximum degree within the subgraph INDUCED by the subset.
    """
    subset_set = set(subset)
    max_deg = 0
    
    for u in subset:
        current_deg = 0
        for v in graph[u]:
            if v in subset_set:
                current_deg += 1
        
        if current_deg > max_deg:
            max_deg = current_deg
            
    return max_deg

def get_vertex_with_subset_degree(graph, subset, target_degree):
    """
    Finds a vertex that has exactly the `target_degree` within the subgraph INDUCED by the subset.
    """
    subset_set = set(subset)
    
    for u in subset:
        current_deg = 0
        for v in graph[u]:
            if v in subset_set:
                current_deg += 1
                
        # If the degree within the subset matches the target, return immediately
        if current_deg == target_degree:
            return u
            
    return None

def find_unique_containing_graphs(k_max_defects, i_target_size, j_target_size, 
                         graph_class, current_order, subextremal_graphs, 
                         time_start=None, timeout=None):
    """
    Generates graphs of order `current_order` that contain at least one of the defective sets from `subextremal_graphs`.
    """
    
    # Lambda for easier timeout checking in generators
    def check_timeout():
        return timeout is not None and (time.time() - time_start) > timeout

    # Select Generation Strategy
    potential_containing_graphs = None
    
    if graph_class in ["chordal", "interval", "unit_interval"]:
        potential_containing_graphs = dr_engine.generate_next_order_chordal(subextremal_graphs, current_order, check_timeout)

    elif graph_class.startswith("K") and graph_class.endswith("-free"):
        a_size = int(graph_class.split("K")[1].split("-")[0])
        potential_containing_graphs = dr_engine.generate_next_order_ka_free(subextremal_graphs, current_order, a_size, check_timeout)
        
    else: 
        potential_containing_graphs = dr_engine.generate_next_order_general(subextremal_graphs, current_order, check_timeout)

    # A generator that checks graph class membership and defective sets
    def find_containing_graphs():
        for graph in potential_containing_graphs:

            # Graph Class Recognition
            if not dr_engine.does_belong_graph_class_incremental(graph, graph_class):
                continue
            
            # Additional Conditions
            max_degree, max_degree_vertex = dr_engine.get_max_degree(graph)

            #if ( max_degree > k_max_defects and
            #    max_degree < j_target_size):
            #
            #    non_neighbors = dr_engine.get_non_neighbors(graph, max_degree_vertex)
            #    max_degree_non_neighbors = get_subset_max_degree(graph, non_neighbors) 
            #    if max_degree_non_neighbors == j_target_size - k_max_defects - 2:
            if( max_degree == i_target_size-2):
                #non_neighbors = dr_engine.get_non_neighbors(graph, max_degree_vertex)
                #if(get_vertex_with_subset_degree(graph, non_neighbors,1) != None):    
                    # Check for k-dense i-set
                    if (i_target_size > 0): # In Ka-free graphs, for large i, dense sets are impossible. (i=0 implies large i)  
                        found_dense_set, subset = dr_engine.has_defective_set_incremental(graph, i_target_size, k_max_defects, check_dense=True)
                        if found_dense_set:
                            yield graph 
                            continue 
                        
                    # Check for k-sparse j-set
                    found_sparse_set, subset = dr_engine.has_defective_set_incremental(graph, j_target_size, k_max_defects, check_dense=False)
                    if found_sparse_set: 
                        yield graph 
                        continue 
            
    # Isomorphism Check
    return dr_engine.unique_iso_nauty(find_containing_graphs())

def main():
    
        k = 1
        i = 7 
        j = 4
        graph_class = "unit_interval"
        target_index = 7
    
        subextremal_graph = dr_utils.get_extremal_graph_at_index(k, i, j, graph_class, target_index) 
        if not subextremal_graph: return

    #selected_path = f"data/{graph_class}/k{k}/R_{graph_class}_k{k}_i{i}_j{j}/order_2_subextremals.g6"
    #with open(selected_path, 'r') as file:
    #    no_of_graphs = sum(1 for line in file)
    #print(f"Total subextremal graphs available: {no_of_graphs}")
#
    #for target_index in range(1, no_of_graphs+1):
    #    with open(selected_path, 'r') as f:
    #        for line_no, line in enumerate(f, start=1):
    #            if line_no == target_index:
    #                subextremal_graph = dr_utils.graph6_to_adj_list(line.strip())

        base_title = f"R^{graph_class}_k{k}({i},{j})"
        for containing_graph in find_unique_containing_graphs(k, i, j, graph_class, len(subextremal_graph), [subextremal_graph]):
            all_subsets = dr_engine.find_all_defective_sets(containing_graph, j, k, check_dense=False)
            for idx, subset in enumerate(all_subsets):
                if idx >= 1:  # Limit for visualization
                    break
                plot_highlight_subset(containing_graph, subset, f"{base_title} {j}-sparse sets:{idx+1}/{len(all_subsets)}", hl_missing_edges=False)

            all_subsets = dr_engine.find_all_defective_sets(containing_graph, j, k, check_dense=True)
            for idx, subset in enumerate(all_subsets):
                if idx >= 1:  # Limit for visualization
                    break
                plot_highlight_subset(containing_graph, subset, f"{base_title} {i}-dense sets:{idx+1}/{len(all_subsets)}", hl_missing_edges=False)

            break  # Limit to first containing graph for demonstration

if __name__ == "__main__":
    main()
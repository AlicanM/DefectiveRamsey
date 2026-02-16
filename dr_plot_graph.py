#!/usr/bin/env python3
# dr_plot_graph.py
#
# Author: Ali Can Milani
# Date:   January 2026

"""
Visualization tool for Extremal Graphs.

DESCRIPTION:
    Uses NetworkX and Matplotlib to draw graphs found during the search.
    It can visualize the graph structure and highlight specific defective 
    sets (k-sparse or k-dense) within the graph.

USAGE:
    Modify the `main()` function to point to a specific result index 
    (from the generated .g6 or .txt files) and run directly.
"""

import networkx as nx
import matplotlib.pyplot as plt

import dr_utils   
import dr_engine 

def plot_simple(graph, title, save_png=False, show_plot=True):
    """
    Draws the graph with a standard layout. 
    """
    if not graph: return

    G = dr_utils.adj_list_to_networkx(graph)
    
    plt.figure(figsize=(10, 8))
    
    #pos = nx.spring_layout(G, seed=481, k=0.9)
    pos = nx.circular_layout(G)

    plt.title(title)

    nx.draw(
        G, pos,
        with_labels=True,
        node_color='lightblue',
        edge_color='#7f8c8d',
        node_size=600,
        font_size=10,
        font_weight='bold',
        width=1.5
    )
    
    if save_png:
        safe_title = title.replace(" ", "_").replace("^", "").replace("(", "").replace(")", "").replace(",", "_")
        filename = f"{safe_title}.png"
        plt.savefig(filename, bbox_inches='tight')
        print(f"Graph saved as: {filename}")
        
    if show_plot:
        plt.show()

def plot_highlight_subset(graph, subset, title, hl_missing_edges=False, save_png=False, show_plot=True):
    """
    Draws the graph highlighting a specific subset.
    """
    if not graph: return

    G = dr_utils.adj_list_to_networkx(graph)
    plt.figure(figsize=(10, 8))
    
    #pos = nx.spring_layout(G, seed=481, k=0.9)
    pos = nx.circular_layout(G)
    
    # Node Coloring
    node_colors = []   
    for node in G.nodes():
        if node in subset:
            node_colors.append("orange")
        else:
            node_colors.append('lightblue') 
            
    nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=600, edgecolors='black')
    nx.draw_networkx_labels(G, pos, font_size=10, font_weight='bold')

    # Edge Coloring
    other_edges = [(u, v) for u, v in G.edges() if not (u in subset and v in subset)]
    if other_edges:
        nx.draw_networkx_edges(G, pos, edgelist=other_edges, edge_color='#7f8c8d', width=1.0, alpha=0.7)

    subset_edges = [(u, v) for u, v in G.edges() if u in subset and v in subset]
    if subset_edges:
        nx.draw_networkx_edges(G, pos, edgelist=subset_edges, edge_color='black', width=2.0)

    if hl_missing_edges:
        subset_non_edges = []
        subset_list = list(subset)
        for idx1 in range(len(subset_list)):
            for idx2 in range(idx1 + 1, len(subset_list)):
                u, v = subset_list[idx1], subset_list[idx2]
                if not G.has_edge(u, v):
                    subset_non_edges.append((u, v))

        if subset_non_edges:
            nx.draw_networkx_edges(G, pos, edgelist=subset_non_edges, edge_color='red', width=2.0, style='dashed')
            

    plt.title(title)
    
    if save_png:
        safe_title = title.replace(" ", "_").replace("^", "_").replace("(", "_").replace(")", "_").replace(",", "_")
        filename = f"{safe_title}.png"
        plt.savefig(filename, bbox_inches='tight')
        print(f"Graph saved as: {filename}")
        
    if show_plot:
        plt.show()

def main():
    
    k = 1
    i = 6
    j = 4
    graph_class = "unit_interval"
    target_index = 2
    
    graph = dr_utils.get_extremal_graph_at_index(k, i, j, graph_class, target_index) 
    if not graph: return

    base_title = f"R_{graph_class}_k{k}_i{i}_j{j}_extremal_{target_index}"
    
    plot_simple(graph, base_title, save_png=True)
        
    #all_subsets = dr_engine.find_all_defective_sets(graph, target_subset_size=7, k_max_defects=1, check_dense=False)
    #for idx, subset in enumerate(all_subsets):
    #        plot_highlight_subset(graph, subset, f"{base_title} {idx+1}/{len(all_subsets)}", hl_missing_edges=True)

if __name__ == "__main__":
    main()
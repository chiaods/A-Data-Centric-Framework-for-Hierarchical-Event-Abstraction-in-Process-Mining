from src.objects.log.hierarchical_case import HierarchicalCase
from src.context_based_event_abstraction.abstraction_instance_identification.define_hcase_relations import define_relation_on_time
from src.context_based_event_abstraction.abstraction_instance_identification.define_hcase_relations import define_relation_on_substance
import itertools
from typing import Tuple, Optional
import networkx as nx


def apply(src_hcase: HierarchicalCase, hcase_to_define: HierarchicalCase):
    # elevated_relations = []
    elevated_inst_pairs = list(itertools.combinations(hcase_to_define, 2))
    for elevated_inst1, elevated_inst2 in elevated_inst_pairs:

        relation = define_relation_on_time.apply(elevated_inst1, elevated_inst2)
        if relation is not None:
            confidence = float('inf')
        elif src_hcase.hierarchy_level > 1:
            direction = define_relation_on_substance.apply(elevated_inst1, elevated_inst2, src_hcase)
            if direction is not None:
                relation, confidence = direction
        if relation is not None:
            hcase_to_define.add_edge(relation[0], relation[1], confidence=confidence)
    remove_cycle_based_on_confidence(hcase_to_define)

    # hcase_to_define.define_relations(elevated_relations)


def remove_cycle_based_on_confidence(hcase: HierarchicalCase) -> None:
    weight_attribute = 'confidence'
    earliest_time = min(hinst.time_start for hinst in hcase)

    root_node = [hinst for hinst in hcase if hinst.time_start == earliest_time][0]

    mwa_edges_to_keep = set()
    all_nodes = list(hcase.nodes())

    for v in all_nodes:
        if v == root_node:
            continue

        best_incoming_edge = None
        max_conf = -float('inf')

        # Find the single highest confidence incoming edge
        for u, _, data in hcase.in_edges(v, data=True):
            conf = data.get(weight_attribute, 0.0)
            if conf > max_conf:
                max_conf = conf
                best_incoming_edge = (u, v)

        if best_incoming_edge:
            mwa_edges_to_keep.add(best_incoming_edge)


    # --- Perform In-Place Edge Removal ---
    # Get all current edges in the graph
    all_current_edges = set(hcase.edges())

    # Calculate the edges to remove: ALL edges MINUS the edges to keep
    edges_to_remove = all_current_edges.difference(mwa_edges_to_keep)

    # Remove the edges that were NOT selected for the arborescence
    hcase.remove_edges_from(edges_to_remove)







    # while True:
    #     try:
    #         cycles = list(nx.simple_cycles(hcase))
    #     except nx.NetworkXNoCycle:
    #         break
    #
    #     if not cycles:
    #         break
    #
    #     # For each cycle, find the edge with lowest confidence
    #     for cycle in cycles:
    #         min_conf = float('inf')
    #         edge_to_remove = None
    #         cycle_nodes = cycle + [cycle[0]]  # close the cycle
    #         for i in range(len(cycle)):
    #             u = cycle_nodes[i]
    #             v = cycle_nodes[i + 1]
    #             conf = hcase[u][v]['confidence']
    #             if conf < min_conf:
    #                 min_conf = conf
    #                 edge_to_remove = (u, v)
    #
    #         if edge_to_remove is not None:
    #             hcase.remove_edge(*edge_to_remove)
    #             # Only remove one edge per iteration to allow re-evaluation of new cycles
    #             break
    #
    #     # Clear existing edges and add back remaining edges
    # hcase.remove_edges_from(list(hcase.edges()))
    # # for u, v, data in G.edges(data=True):
    # #     hcase.add_edge(u, v, confidence=data['confidence'])














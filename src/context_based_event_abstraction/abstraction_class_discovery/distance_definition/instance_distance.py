from src.core.config import ContextBasedConfig
from typing import Set, Union
from multiset import Multiset
from . import compute_ged
import networkx as nx


def apply(context1, context2) -> float:
    # config = ContextBasedConfig.instance()

    # if config.struc_repre == ContextBasedConfig.StructuralRepresentation.SET or \
    #         config.struc_repre == ContextBasedConfig.StructuralRepresentation.MULTISET:
    if isinstance(context1, set) or isinstance(context1, frozenset) or isinstance(context1, Multiset):
        return jaccard_distance(context1, context2)
    elif isinstance(context1, nx.DiGraph):
    # elif config.struc_repre == ContextBasedConfig.StructuralRepresentation.GRAPH:
        # return graph_edit_distance_based_on_node_label(context1, context2)
        return compute_ged.apply(context1, context2)
    else:
        print(type(context1))


def jaccard_distance(context1: Union[Set, Multiset], context2: Union[Set, Multiset]) -> float:
    intersection = context1.intersection(context2)
    union = context1.union(context2)
    if len(union) > 0:
        return 1 - len(intersection) / len(union)
    return 0



# def graph_edit_distance_based_on_node_label(context1: nx.DiGraph, context2: nx.DiGraph) -> float:
#     def _instance_match(node1, node2):
#         label1 = node1.get('label', '')
#         label2 = node2.get('label', '')
#         return label1.lower() == label2.lower()
#     # ged = nx.graph_edit_distance(context1, context2, node_match=_instance_match, timeout=10)
#
#     try:
#         ged = nx.graph_edit_distance(context1, context2, node_match=_instance_match, timeout=10)
#     except Exception as e:
#         print(f"GED computation failed: {e}")
#         ged = None
#
#     if ged is None:
#         print("Exact GED timed out, using approximation...")
#         # Use the approximation algorithm which is much faster
#         ged_gen = nx.optimize_graph_edit_distance(
#             context1, context2,
#             node_match=_instance_match,
#             upper_bound=None  # Let it find the best approximation
#         )
#         ged = min(ged_gen)  # Get the best approximation found
#         print(f"Using approximate GED: {ged}")
#
#     normalized_factor = len(context1.nodes) + len(context1.edges) + len(context2.nodes) + len(context2.edges)
#     return ged / normalized_factor if normalized_factor > 0 else ged






# def custom_label_match(node1_attrs, node2_attrs):
#     """Custom node label comparison with advanced logic"""
#     label1 = node1_attrs.get('label', '')
#     label2 = node2_attrs.get('label', '')
#
#     # Example 1: Case-insensitive comparison
#     if label1.lower() == label2.lower():
#         return 0  # Perfect match
#     return 1
#
# def _instance_match(a, b):
#     return custom_label_match(a, b) == 0  # Returns True/False only


# # distance = nx.graph_edit_distance(G1, G2,
# #     node_match=lambda a,b: a['label'] == b['label'],
# #     edge_match=lambda a,b: a['weight'] == b['weight'])




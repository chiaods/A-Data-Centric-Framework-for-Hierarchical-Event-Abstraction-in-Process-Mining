from src.objects.log.hierarchical_log import HierarchicalLog
from networkx.algorithms.dag import transitive_reduction


def apply(hlog: HierarchicalLog) -> None:
    for hcase in hlog:
        hcase_graph_reduced = transitive_reduction(hcase.to_plain_graph())
        edges_to_remove = [edge for edge in hcase.edges if edge not in hcase_graph_reduced.edges]
        hcase.remove_edges_from(edges_to_remove)
from src.objects.log.hierarchical_case import HierarchicalCase
from src.objects.log.hierarchical_instance import HierarchicalInstance
from typing import List
import networkx as nx
from networkx.algorithms.dag import transitive_reduction


def apply(hcase: HierarchicalCase) -> List[List[HierarchicalInstance]]:
    acnames = {hinstance._abstr_class for hinstance in hcase}
    abstr_insts = []
    for acname in acnames:
        instances = [hinstance for hinstance in hcase if hinstance._abstr_class == acname]
        ac_graph = hcase.subgraph(instances).copy()
        ac_graph_reduced = transitive_reduction(ac_graph.to_plain_graph())

        for component in nx.weakly_connected_components(ac_graph_reduced):
            subcase = ac_graph.subgraph(component).copy()
            hinsts_in_subcase = [hinst for hinst in subcase.nodes()]
            abstr_insts.append([hinst for hinst in hcase if hinst in hinsts_in_subcase])
    return abstr_insts

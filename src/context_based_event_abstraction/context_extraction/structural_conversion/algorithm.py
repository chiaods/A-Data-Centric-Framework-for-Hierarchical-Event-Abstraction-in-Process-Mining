from src.context_based_event_abstraction.typing import NeighboringInstances, InstanceContext
from src.objects.log.hierarchical_log import HierarchicalLog
from src.objects.log.hierarchical_case import HierarchicalCase
from src.objects.log.hierarchical_instance import HierarchicalInstance
from src.core.config import ContextBasedConfig
from multiset import Multiset
from typing import List, Set, Union
import networkx as nx


def apply(neighboring_instances: NeighboringInstances, hlog: HierarchicalLog) -> InstanceContext:
    config = ContextBasedConfig.instance()
    instance_context = {}
    for hinstance, neighbors in neighboring_instances.items():
        preceding_instances, succeeding_instances = neighbors
        builder = _REPRESENTATION_BUILDERS.get(config.struc_repre.name)
        if not builder:
            raise ValueError(f"Unsupported structural representation: {config.struc_repre}")

        if config.struc_repre == config.StructuralRepresentation.GRAPH:
            hcase = None
            if preceding_instances + succeeding_instances:
                hcase = hlog.hcase_map[(preceding_instances + succeeding_instances)[0].case_concept_name]
            preceding_context = builder(preceding_instances, config.cxt_attr, hcase)
            succeeding_context = builder(succeeding_instances, config.cxt_attr, hcase)
        else:
            preceding_context = builder(preceding_instances, config.cxt_attr)
            succeeding_context = builder(succeeding_instances, config.cxt_attr)

        instance_context[hinstance] = (preceding_context, succeeding_context)
    return instance_context


def _construct_set_context(hinstances: List[HierarchicalInstance], context_attr: str) -> Set[Union[str, int, float]]:
    return {getattr(hinst, context_attr) for hinst in hinstances}


def _construct_multiset_context(hinstances: List[HierarchicalInstance], context_attr: str) -> Multiset[Union[str, int, float]]:
    return Multiset([getattr(hinst, context_attr) for hinst in hinstances])


def _construct_graph_context(hinstances: list[HierarchicalInstance], context_attr: str, hcase: HierarchicalCase) -> nx.DiGraph:
    context_graph = nx.DiGraph()
    for hinst in hinstances:
        label = getattr(hinst, context_attr)
        context_graph.add_node(hinst, label=label)
    for hinst1, hinst2 in hcase.edges():
        if hinst1 in hinstances and hinst2 in hinstances:
            context_graph.add_edge(hinst1, hinst2)
    return context_graph


_REPRESENTATION_BUILDERS = {
    'SET': _construct_set_context,
    'MULTISET': _construct_multiset_context,
    'GRAPH': _construct_graph_context
}


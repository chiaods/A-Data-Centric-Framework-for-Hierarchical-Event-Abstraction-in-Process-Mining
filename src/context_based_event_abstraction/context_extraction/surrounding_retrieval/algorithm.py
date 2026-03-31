from src.objects.log.hierarchical_instance import HierarchicalInstance
from src.objects.log.hierarchical_case import HierarchicalCase
from src.objects.log.hierarchical_log import HierarchicalLog
from typing import Dict, Union
from src.core.config import ContextBasedConfig
import networkx as nx
from datetime import timedelta
from src.context_based_event_abstraction.typing import DirectedSurroundingInstances, SurroundingInstances, NeighboringInstances


def apply(hlog: HierarchicalLog) -> NeighboringInstances:
    surrounding_instances: Dict[HierarchicalInstance, SurroundingInstances] = {}
    for hcase in hlog:
        for hinstance in hcase:
            preceding_instances = extract_neighbors(hinstance, hcase, 'preceding')
            succeeding_instances = extract_neighbors(hinstance, hcase, 'succeeding')
            surrounding_instances[hinstance] = (preceding_instances, succeeding_instances)
    return surrounding_instances


def extract_neighbors(hinstance: HierarchicalInstance, hcase: HierarchicalCase, direction: str):
    config = ContextBasedConfig.instance()
    window_type = config.window_type.name  # 'STEP' or 'DURATION'
    func = _WINDOW_DISPATCH[window_type][direction]
    return func(hinstance, hcase, config.window_size, direction)


def _get_neighbors(hinstance: HierarchicalInstance, hcase: HierarchicalCase,
                   window: Union[int, timedelta], direction: str, method: str):
    if method == 'STEP':
        return _get_step_based_neighbors(hinstance, hcase, window, direction)
    elif method == 'DURATION':
        return _get_duration_based_neighbors(hinstance, hcase, window, direction)


def _get_step_based_neighbors(hinstance: HierarchicalInstance, hcase: HierarchicalCase,
                              max_steps: int, direction: str):
    graph = _get_traversal_graph(hcase.to_plain_graph(), direction)
    lengths = nx.single_source_shortest_path_length(graph, hinstance, cutoff=max_steps)
    return [hcase.hinstance_map[hinst.concept_instance] for hinst, dist in lengths.items() if dist > 0]


def _get_duration_based_neighbors(hinstance: HierarchicalInstance, hcase: HierarchicalCase,
                                  max_duration: timedelta, direction: str) -> DirectedSurroundingInstances:
    if direction == 'preceding':
        return [other for other in hcase if
                other.time_complete < hinstance.time_start and
                other.time_start >= hinstance.time_start - max_duration]
    elif direction == 'succeeding':
        return [other for other in hcase if
                other.time_start > hinstance.time_complete and
                other.time_complete <= hinstance.time_complete + max_duration]
    else:
        raise ValueError(f"Unsupported direction (preceding or succeeding): {direction}")


def _get_traversal_graph(hcase_graph: nx.DiGraph, direction: str):
    if direction == 'preceding':
        return hcase_graph.reverse()
    elif direction == 'succeeding':
        return hcase_graph
    else:
        raise ValueError(f"Unsupported direction: {direction}")


_WINDOW_DISPATCH = {
    'STEP': {
        'preceding': _get_step_based_neighbors,
        'succeeding': _get_step_based_neighbors
    },
    'DURATION': {
        'preceding': _get_duration_based_neighbors,
        'succeeding': _get_duration_based_neighbors
    }
}
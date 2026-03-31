from src.context_based_event_abstraction.typing import InstanceContext, ActivityContext, AggregatedActivityContext, StructuralRepresentations
from typing import List
from collections import defaultdict, Counter
from src.core.config import ContextBasedConfig
from multiset import Multiset
import networkx as nx
from src.context_based_event_abstraction.utils import util


def apply(instance_context: InstanceContext) -> ActivityContext:
    preceding_context_elements, succeeding_context_elements = extract_context_elements(instance_context)

    activity_context = {}
    for act, preceding_contexts in preceding_context_elements.items():
        succeeding_contexts = succeeding_context_elements[act]
        preceding_act_context = aggregate_contexts(preceding_contexts)
        succeeding_act_context = aggregate_contexts(succeeding_contexts)
        activity_context[act] = (preceding_act_context, succeeding_act_context)
    return activity_context


def extract_context_elements(hinst_cxt: InstanceContext) -> \
        tuple[dict[str, list[StructuralRepresentations]], dict[str, list[StructuralRepresentations]]]:
    preceding, succeeding = defaultdict(list), defaultdict(list)
    for hinst, (prec, succ) in hinst_cxt.items():
        preceding[hinst.concept_name].append(prec)
        succeeding[hinst.concept_name].append(succ)
    return preceding, succeeding


def aggregate_contexts(contexts: List[StructuralRepresentations]) -> AggregatedActivityContext:
    config = ContextBasedConfig.instance()
    aggregator = _AGGREGATORS.get(config.struc_repre.name)
    if aggregator is None:
        raise ValueError(f"Unsupported structural representation: {config.struc_repre}")
    return aggregator(contexts)


def aggregate_graphs(graphs: list[nx.DiGraph]) -> list[tuple[nx.DiGraph, int]]:
    aggregated: list[tuple[nx.DiGraph, int]] = []
    for g in graphs:
        for i, (existing_graph, count) in enumerate(aggregated):
            if util.is_isomorphic(existing_graph, g, label_attr='label'):
                aggregated[i] = (existing_graph, count + 1)
                break
        else:
            aggregated.append((g.copy(), 1))
    return aggregated


_AGGREGATORS = {
    'SET': lambda contexts: [(set(cxt), cnt) for cxt, cnt in Counter(frozenset(context) for context in contexts).items()],
    'MULTISET': lambda contexts: [
        (Multiset(dict(frozen_multiset)), cnt)
        for frozen_multiset, cnt in Counter(frozenset(ctx.items()) for ctx in contexts).items()
    ],
    'GRAPH': lambda contexts: aggregate_graphs(contexts)
}




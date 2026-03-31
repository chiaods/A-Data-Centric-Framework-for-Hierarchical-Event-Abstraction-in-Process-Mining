from src.context_based_event_abstraction.typing import AggregatedActivityContext, StructuralRepresentations
from typing import List, Tuple
import numpy as np
from src.core.config import ContextBasedConfig
from ...utils import util
# from . import instance_distance
from pyemd import emd as pyemd
from numpy.typing import NDArray
from . import compute_ground_distance_matrix


def apply(context1: AggregatedActivityContext, context2: AggregatedActivityContext) -> Tuple[float, float]:
    all_contexts = _sort_unique_context([tup[0] for tup in context1], [tup[0] for tup in context2])
    context1_weights = weight_context(context1, all_contexts)
    context2_weights = weight_context(context2, all_contexts)
    distance_matrix = compute_ground_distance_matrix.apply(all_contexts)
    emd = pyemd(context1_weights, context2_weights, distance_matrix)

    # if normalized:
    context1_weights_normalized = context1_weights / sum([tup[1] for tup in context1])
    context2_weights_normalized = context2_weights / sum([tup[1] for tup in context2])
    emd_normalized = pyemd(context1_weights_normalized, context2_weights_normalized, distance_matrix)

    return emd, emd_normalized


def _sort_unique_context(context1: List[StructuralRepresentations], context2: List[StructuralRepresentations]) -> List[StructuralRepresentations]:
    config = ContextBasedConfig.instance()
    all_contexts = util.union_struc_repres(context1 + context2, config.struc_repre, 'label')
    return list(all_contexts)


def weight_context(context: AggregatedActivityContext, all_context: List[StructuralRepresentations]) -> NDArray[np.float64]:
    config = ContextBasedConfig.instance()
    weights = np.zeros(len(all_context), dtype=np.float64)

    if config.struc_repre == ContextBasedConfig.StructuralRepresentation.SET:
        frozen_contexts = {frozenset(cxt): float(cnt) for cxt, cnt in context}
        for i, frozencontext in enumerate(all_context):
            weights[i] = frozen_contexts.get(frozencontext, 0.0)

    elif config.struc_repre == ContextBasedConfig.StructuralRepresentation.MULTISET:
        frozen_contexts = {frozenset(cxt.items()): float(cnt) for cxt, cnt in context}
        for i, frozencontext in enumerate(all_context):
            weights[i] = frozen_contexts.get(frozencontext, 0.0)

    elif config.struc_repre == ContextBasedConfig.StructuralRepresentation.GRAPH:
        for i, graph in enumerate(all_context):
            for g, cnt in context:
                if util.is_isomorphic(graph, g, 'label'):
                    weights[i] = float(cnt)
                    break

    else:
        raise ValueError(f"Unsupported structural representation: {config.struc_repre}")

    return weights






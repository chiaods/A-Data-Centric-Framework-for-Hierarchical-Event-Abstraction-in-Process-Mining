from src.objects.log.hierarchical_instance import HierarchicalInstance
from src.objects.log.hierarchical_case import HierarchicalCase
from typing import Tuple, Optional
import itertools
import math


def apply(hinst1: HierarchicalInstance, hinst2: HierarchicalInstance, src_hcase: HierarchicalCase) -> \
        Optional[Tuple[Tuple[HierarchicalInstance, HierarchicalInstance], float]]:

    hinstances1 = hinst1._constituting_elems
    hinstances2 = hinst2._constituting_elems

    total_cnt = len(hinstances1) * len(hinstances2)
    threshold = total_cnt * 0.5

    forward = sum(1 for hinst1, hinst2 in itertools.product(hinstances1, hinstances2)
                  if src_hcase.has_edge(hinst1, hinst2))
    backward = sum(1 for hinst1, hinst2 in itertools.product(hinstances1, hinstances2)
                   if src_hcase.has_edge(hinst2, hinst1))

    z_score = compute_edge_confidence(forward, backward)
    if forward > threshold:
        return (hinst1, hinst2), z_score
    elif backward > threshold:
        return (hinst2, hinst1), z_score
    else:
        return None


def compute_edge_confidence(forward, backward):
    """
    Compute z-score confidence between forward and backward counts.
    """
    n = forward+backward
    if n == 0:
        return 0.0  # no directional evidence
    p = forward / n
    p = min(max(p, 1e-12), 1 - 1e-12)  # avoid division by zero
    se = math.sqrt(p * (1 - p) / n)
    z = abs((p - 0.5) / se) if se > 0 else 0.0
    return z
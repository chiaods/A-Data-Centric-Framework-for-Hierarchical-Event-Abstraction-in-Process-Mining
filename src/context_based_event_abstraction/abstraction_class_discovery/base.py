from typing import Optional, Tuple
from src.context_based_event_abstraction.typing import Context, Memberships, Name2AbstractionClassesMapping, DistanceMatrix
from src.context_based_event_abstraction.abstraction_class_discovery.clustering_on_context import algorithm as clustering_algo
from .abstraction_class_extraction import algorithm as abstraction_class_extraction
from src.context_based_event_abstraction.utils import util
from src.core.config import ContextBasedConfig
from bidict import bidict
from src.context_based_event_abstraction.abstraction_class_discovery.distance_definition.algorithm import DISTANCECOMPUTATION_MAP
import numpy as np
import random


def apply(contexts: Context) -> Tuple[Optional[Name2AbstractionClassesMapping], Optional[Memberships], Optional[dict]]:

    elem2idx_mapping = util.index_elements(list(contexts.keys()))
    distance_matrix = compute_distance_matrix(contexts, elem2idx_mapping)
    membership_matrix = clustering_algo.apply(distance_matrix)

    if membership_matrix is None: return None, None, None

    named_abstraction_classes, memberships = abstraction_class_extraction.apply(membership_matrix, elem2idx_mapping)

    if named_abstraction_classes is None:
        return None, None, None

    distance_dicto = util.transform_distance(distance_matrix, elem2idx_mapping)
    return named_abstraction_classes, memberships, distance_dicto


def compute_distance_matrix(contexts: Context, elem2idx_mapping: bidict) -> DistanceMatrix:
    config = ContextBasedConfig.instance()
    # elem2idx_mapping = util.index_elements(list(contexts.keys()))
    distance_computation = DISTANCECOMPUTATION_MAP[type(config)]
    preceding_matrix, succeeding_matrix = distance_computation.compute(contexts, elem2idx_mapping)
    distance_matrix = (preceding_matrix + succeeding_matrix) * 0.5
    return distance_matrix


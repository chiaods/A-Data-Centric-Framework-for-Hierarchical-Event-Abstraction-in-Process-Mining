from src.context_based_event_abstraction.typing import MembershipMatrix, DistanceMatrix
from src.core.config import ContextBasedConfig
from . import clustering
from . import find_optimal_number_of_clusters


def apply(distance_matrix: DistanceMatrix) -> MembershipMatrix:
    config = ContextBasedConfig.instance()

    data_matrix = distance_matrix if config.clustering_metrics == ContextBasedConfig.ClusteringMetricsType.DISTANCE \
        else 1 - distance_matrix

    if 'n_clusters' in config.kwargs:
        optimal_k = find_optimal_number_of_clusters.apply(data_matrix)
        if optimal_k is None: return
        config.kwargs['n_clusters'] = int(optimal_k)

    membership_matrix = clustering.apply(data_matrix, config.clustering_constructor())
    return membership_matrix





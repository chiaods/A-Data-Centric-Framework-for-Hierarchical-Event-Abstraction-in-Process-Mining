from src.core.config import ContextBasedConfig
from typing import Any, List
import numpy as np
from src.context_based_event_abstraction.typing import MembershipMatrix
from bidict import bidict


def apply(data_matrix, clusterer: Any) -> MembershipMatrix:
    config = ContextBasedConfig.instance()
    clusterer.fit(data_matrix)

    if config.clustering_type == ContextBasedConfig.ClusteringType.HARD:
        cluster_labels = clusterer.labels_
        return format_hard_clustering_result(cluster_labels)
    elif config.clustering_type == ContextBasedConfig.ClusteringType.SOFT:
        return clusterer.probability_matrix_


def format_hard_clustering_result(cluster_labels: List[int]) -> MembershipMatrix:
    cluster_labels = np.asarray(cluster_labels)
    if cluster_labels.ndim != 1:
        raise ValueError("Input must be a 1D array of cluster labels")

    # Handle noise/outliers (labels < 0)
    valid_mask = cluster_labels >= 0
    n_samples = len(cluster_labels)

    if not np.any(valid_mask):
        return None

    # Map original labels to contiguous indices
    unique_labels = sorted(set(cluster_labels[valid_mask]))
    cluster_label2idx_mapping = bidict({lbl: idx for idx, lbl in enumerate(unique_labels)})
    n_clusters = len(unique_labels)

    membership_matrix = np.zeros((n_samples, n_clusters), dtype=np.float32)

    # Set membership values
    valid_idx = np.where(cluster_labels >= 0)[0]
    mapped_labels = np.array([cluster_label2idx_mapping[lbl] for lbl in cluster_labels[valid_idx]])
    membership_matrix[valid_idx, mapped_labels] = 1.0
    return membership_matrix

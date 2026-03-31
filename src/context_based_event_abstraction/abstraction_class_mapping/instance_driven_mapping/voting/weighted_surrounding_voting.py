from src.objects.log.hierarchical_log import HierarchicalLog
from src.objects.log.hierarchical_instance import HierarchicalInstance
import networkx as nx
from typing import List
from src.core.config import ContextBasedConfig
import random
from src.context_based_event_abstraction.abstraction_class_mapping.util import get_unmapped_instances


def apply(hlog: HierarchicalLog, name2abstractionclass_mapping):
    config = ContextBasedConfig.instance()
    for hcase in hlog:
        reversed_hcase_graph = hcase.reverse_as_digraph()
        for hinstance in get_unmapped_instances(hcase):
            valid_acnames = {acname for acname, fs in name2abstractionclass_mapping.items()
                             if hinstance.concept_name in fs}
            other_valid_instances = [hinst for hinst in hcase if hinst is not hinstance and
                                     hasattr(hinst, '_abstr_class') and hinst._abstr_class in valid_acnames]
            inst2dist_mapping = {}
            for hinst in other_valid_instances:
                if nx.has_path(hcase, hinstance, hinst):
                    similarity = compute_weighted_similarity(hinstance, hinst, hcase)
                elif nx.has_path(reversed_hcase_graph, hinstance, hinst):
                    similarity = compute_weighted_similarity(hinstance, hinst, reversed_hcase_graph)
                else: continue

                if similarity > config.wsv_threshold: inst2dist_mapping[hinst] = similarity

            if inst2dist_mapping:
                max_similarity = max(inst2dist_mapping.values())
                most_similar_instances = [inst for inst, similarity in inst2dist_mapping.items() if similarity == max_similarity]
                if most_similar_instances:
                    chosen = random.choice(most_similar_instances)
                    hinstance._abstr_class = chosen._abstr_class


def compute_weighted_similarity(concept_instance1: HierarchicalInstance, concept_instance2: HierarchicalInstance,
                                hcase: nx.DiGraph, alpha: float = 0.5):
    paths = list(nx.all_simple_paths(hcase, source=concept_instance1, target=concept_instance2))
    weighted_similarity = []
    for path in paths:
        similarity = compute_similarity_from_path(path, alpha, hcase)
        weighted_similarity.append(similarity)
    return max(weighted_similarity)


def compute_similarity_from_path(path: List[str], alpha: float, hcase: nx.DiGraph):
    total = alpha * hcase[path[0]][path[1]]['similarity']
    subsequent_impact = 0
    for start_pos in range(1, len(path) - 1):
        u, v = path[start_pos], path[start_pos + 1]
        decay = (1 - alpha) ** (start_pos + 1)
        subsequent_impact += decay * hcase[u][v]['similarity']
    total += (1 - alpha) * subsequent_impact
    return total


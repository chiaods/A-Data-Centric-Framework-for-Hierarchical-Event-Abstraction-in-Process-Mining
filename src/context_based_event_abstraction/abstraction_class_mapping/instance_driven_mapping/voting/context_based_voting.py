from typing import Dict, List, Iterable, Mapping
from collections import defaultdict
import statistics
from math import inf
import random

from src.objects.log.hierarchical_log import HierarchicalLog
from src.objects.log.hierarchical_instance import HierarchicalInstance
from src.core.config import ContextBasedConfig
from src.context_based_event_abstraction.abstraction_class_mapping.util import get_unmapped_instances


def apply(hlog: HierarchicalLog,
          distance_dicto: Mapping[tuple[HierarchicalInstance, HierarchicalInstance], float],
          name2abstractionclass_mapping: Mapping[str, Iterable[str]]) -> None:

    config = ContextBasedConfig.instance()
    ac2instances_mapping = group_mapped_hierarchical_instances(hlog, name2abstractionclass_mapping)

    for hcase in hlog:
        for hinstance in get_unmapped_instances(hcase):
            valid_acnames = {acname for acname, fs in name2abstractionclass_mapping.items()
                             if hinstance.concept_name in fs}
            ac_distances = {acname: compute_distance_to_abstraction_class(hinstance, distance_dicto,
                                                                          ac2instances_mapping.get(acname, []))
                            for acname in valid_acnames}

            if not ac_distances: continue

            min_distance = min(ac_distances.values())
            if min_distance > config.cbv_threshold: continue

            best_acnames = {acname for acname, dist in ac_distances.items()
                            if dist == min_distance}

            if best_acnames:
                hinstance._abstr_class = random.choice(sorted(best_acnames))


def group_mapped_hierarchical_instances(hlog: HierarchicalLog, name2abstractionclass_mapping) -> Dict[str, List[HierarchicalInstance]]:
    class_mapping = defaultdict(list)

    for hcase in hlog:
        for hinstance in hcase:
            class_name = getattr(hinstance, "_abstr_class", None)
            if class_name in name2abstractionclass_mapping:
                class_mapping[class_name].append(hinstance)
    return dict(class_mapping)


def compute_distance_to_abstraction_class(hinstance: HierarchicalInstance,
                                          distance_dicto,
                                          ac_instances: List[HierarchicalInstance]) -> float:
    if not ac_instances:
        return inf
    distances = [distance_dicto[(hinstance, ac_inst)] for ac_inst in ac_instances]
    return statistics.mean(distances) if distances else inf







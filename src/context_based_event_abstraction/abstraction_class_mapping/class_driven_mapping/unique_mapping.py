from src.objects.log.hierarchical_log import HierarchicalLog
from src.context_based_event_abstraction.typing import Name2AbstractionClassesMapping
from collections import Counter
from typing import Dict


def apply(hlog: HierarchicalLog, abstraction_classes: Name2AbstractionClassesMapping):
    unique_classes_mapping = get_unique_classes(abstraction_classes)
    map_unique_classes(hlog, unique_classes_mapping)


def get_unique_classes(abstraction_classes: Name2AbstractionClassesMapping) -> Dict[str, str]:
    counts = Counter(
        ha for acs in abstraction_classes.values() for ha in acs
    )

    unique_has = {ha for ha, count in counts.items() if count == 1}

    return {ha: ac_name for ha in unique_has for ac_name, fs in abstraction_classes.items() if ha in fs}


def map_unique_classes(hlog: HierarchicalLog, unique_classes_mapping: Dict[str, str]) -> None:
    for hierarchical_case in hlog:
        for hierarchical_instance in hierarchical_case:
            if hierarchical_instance.concept_name in unique_classes_mapping:
                hierarchical_instance._abstr_class = unique_classes_mapping[hierarchical_instance.concept_name]



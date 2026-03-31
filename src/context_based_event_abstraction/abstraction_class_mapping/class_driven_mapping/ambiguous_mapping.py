from collections import Counter
from typing import List, Optional
from itertools import chain
import random

from src.objects.log.hierarchical_log import HierarchicalLog
from src.context_based_event_abstraction.typing import Name2AbstractionClassesMapping
from src.objects.log.hierarchical_instance import HierarchicalInstance
from src.objects.log.hierarchical_case import HierarchicalCase
from ..util import is_case_mapping_complete, get_unmapped_instances


def apply(hlog: HierarchicalLog, abstraction_classes: Name2AbstractionClassesMapping) -> None:
    print('here')
    for hcase in hlog:
        map_on_case(hcase, abstraction_classes)
        if not is_case_mapping_complete(hcase):
            complete_random_mappings(hcase, abstraction_classes)


def map_on_case(hcase: HierarchicalCase, abstraction_classes: Name2AbstractionClassesMapping, max_iterations: int = 1000):
    for _ in range(max_iterations):
        if not update_unmapped_instances(hcase, abstraction_classes):
            break


def update_unmapped_instances(hcase: HierarchicalCase, abstraction_classes: Name2AbstractionClassesMapping) -> bool:
    """Update all unmapped instances, returns True if any changes made."""
    changed = False
    for hinstance in get_unmapped_instances(hcase):
        best = find_best_abstraction_class(hinstance, hcase, abstraction_classes)
        if best and getattr(hinstance, "_abstr_class", None) != best:
            hinstance._abstr_class = best
            changed = True
    return changed


def find_best_abstraction_class(instance: HierarchicalInstance, hcase: HierarchicalCase,
                                abstraction_classes: Name2AbstractionClassesMapping, existing_threshold: float = 0.5) -> Optional[str]:
    adjacent_acs = identify_adjacent_abstraction_classes(instance, hcase, existing_threshold)
    applicable_acs = select_applicable_acs(instance.concept_name, abstraction_classes)
    return next((ac for ac in adjacent_acs if ac in applicable_acs), None)


def identify_adjacent_abstraction_classes(instance: HierarchicalInstance, hcase: HierarchicalCase, existing_threshold: float) -> List[str]:
    adjacent_instance_ids = list(chain(hcase.predecessors(instance), hcase.successors(instance)))
    adjacent_instances = [hi for hi in hcase if hi.concept_instance in adjacent_instance_ids]
    adjacent_acs = [getattr(hi, '_abstr_class', None) for hi in adjacent_instances if getattr(hi, '_abstr_class', None)]

    if not adjacent_acs or len(adjacent_acs)/len(adjacent_instances) > existing_threshold:
        return []
    return [ac for ac, _ in Counter(adjacent_acs).most_common()]


def select_applicable_acs(concept_name: str, abstraction_classes: Name2AbstractionClassesMapping) -> List[str]:
    return [ac_name for ac_name, fs in abstraction_classes.items() if concept_name in fs]


def complete_random_mappings(hcase: HierarchicalCase, abstraction_classes: Name2AbstractionClassesMapping) -> None:
    for hinstance in get_unmapped_instances(hcase):
        best = find_best_abstraction_class(hinstance, hcase, abstraction_classes, existing_threshold=0)
        if best:
            hinstance._abstr_class = best
        else:
            applicable_acs = select_applicable_acs(hinstance.concept_name, abstraction_classes)
            hinstance._abstr_class = random.choice(applicable_acs)


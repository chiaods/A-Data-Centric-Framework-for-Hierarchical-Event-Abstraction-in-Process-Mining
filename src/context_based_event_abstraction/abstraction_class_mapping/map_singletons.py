from src.objects.log.hierarchical_log import HierarchicalLog
from src.context_based_event_abstraction.typing import Name2AbstractionClassesMapping
from bidict import bidict


def apply(hlog: HierarchicalLog, abstraction_classes: Name2AbstractionClassesMapping):
    singleton_mapping = bidict({
        acname: next(iter(fs))
        for acname, fs in abstraction_classes.items() if len(fs) == 1
    })

    singleton_values_set = set(singleton_mapping.values())

    for hcase in hlog:
        for hinst in hcase:
            if hinst.concept_name in singleton_values_set:
                hinst._abstr_class = singleton_mapping.inverse[hinst.concept_name]
from src.objects.log.hierarchical_log import HierarchicalLog
from src.context_based_event_abstraction.typing import Name2AbstractionClassesMapping, Memberships
from src.core.config import ContextBasedConfig, ClassDrivenConfig, InstanceDrivenConfig
from .class_driven_mapping import algorithm as class_driven_mapping
from .instance_driven_mapping import algorithm as instance_driven_mapping
from typing import Optional
from . import map_singletons


def apply(hlog: HierarchicalLog,
          abstraction_classes: Name2AbstractionClassesMapping,
          memberships: Optional[Memberships] = None,
          distance_dicto: Optional = None) -> None:

    config = ContextBasedConfig.instance()
    map_singletons.apply(hlog, abstraction_classes)

    if isinstance(config, ClassDrivenConfig):
        class_driven_mapping.apply(hlog, abstraction_classes)
    elif isinstance(config, InstanceDrivenConfig):
        instance_driven_mapping.apply(hlog, memberships,
                                      distance_dicto,
                                      abstraction_classes)

        for hcase in hlog:
            for hinst in hcase:
                if not hasattr(hinst, '_abstr_class'):
                    print(hinst)
                    raise ValueError("abstraction_class_mapping done")


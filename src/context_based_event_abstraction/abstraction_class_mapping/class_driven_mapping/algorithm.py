from src.objects.log.hierarchical_log import HierarchicalLog
from src.context_based_event_abstraction.typing import Name2AbstractionClassesMapping
from . import unique_mapping, ambiguous_mapping
from ..util import is_log_mapping_complete


def apply(hlog: HierarchicalLog, abstraction_classes: Name2AbstractionClassesMapping) -> None:
    unique_mapping.apply(hlog, abstraction_classes)
    if is_log_mapping_complete(hlog):
        return
    ambiguous_mapping.apply(hlog, abstraction_classes)







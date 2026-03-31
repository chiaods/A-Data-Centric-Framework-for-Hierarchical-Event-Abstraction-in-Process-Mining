from src.objects.log.hierarchical_case import HierarchicalCase
from src.objects.log.hierarchical_log import HierarchicalLog
from src.objects.log.hierarchical_log import HierarchicalInstance
from typing import List, Union


def is_log_mapping_complete(hlog: HierarchicalLog) -> bool:
    return all(is_case_mapping_complete(hcase) for hcase in hlog)


def is_case_mapping_complete(hcase: HierarchicalCase) -> bool:
    return all(getattr(hinstance, '_abstr_class', None) is not None for hinstance in hcase)


def get_unmapped_instances(hinstance_stream: Union[HierarchicalCase, List[HierarchicalInstance]]) -> List[HierarchicalInstance]:
    return [hinstance for hinstance in hinstance_stream if not getattr(hinstance, '_abstr_class', None)]
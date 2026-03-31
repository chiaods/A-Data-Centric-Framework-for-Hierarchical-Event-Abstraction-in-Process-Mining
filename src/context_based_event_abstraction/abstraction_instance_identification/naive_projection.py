from src.objects.log.hierarchical_case import HierarchicalCase
from src.objects.log.hierarchical_instance import HierarchicalInstance
from typing import List


def apply(hcase: HierarchicalCase) -> List[List[HierarchicalInstance]]:
    abstr_classes = {hinstance._abstr_class for hinstance in hcase}
    return [[hinstance for hinstance in hcase if hinstance._abstr_class == abstr_class]
            for abstr_class in abstr_classes]
from src.objects.log.hierarchical_instance import HierarchicalInstance
from typing import Tuple, Optional


# ToDo: to general hcase relatino construction
def apply(hinst1: HierarchicalInstance, hinst2: HierarchicalInstance) -> \
        Optional[Tuple[HierarchicalInstance, HierarchicalInstance]]:
    if hinst1.time_start < hinst1.time_complete and hinst2.time_start < hinst2.time_complete:
        allen_relation = based_on_allen_relation(hinst1, hinst2)
        if allen_relation in ['before', 'meets', 'overlaps']:
            return (hinst1, hinst2)
        elif allen_relation in ['after', 'met-by', 'overlapped-by']:
            return (hinst2, hinst1)
        else:
            return None
    elif hinst1.time_start == hinst1.time_complete and hinst2.time_start == hinst2.time_complete:
        return define_points_relation(hinst1, hinst2)
    else:
        if hinst1.time_start == hinst1.time_complete:
            point_hinst = hinst1
        elif hinst2.time_start == hinst2.time_complete:
            point_hinst = hinst2
        else:
            raise ValueError('No Instant Instance')

        if hinst1.time_start < hinst1.time_complete:
            interval_hinst = hinst1
        elif hinst2.time_start < hinst2.time_complete:
            interval_hinst = hinst2
        else:
            raise ValueError('No Interval Instance')

        return define_point_interval_relation(interval_hinst, point_hinst)


def based_on_allen_relation(hinst1: HierarchicalInstance, hinst2: HierarchicalInstance) -> str:
    if hinst1.time_complete < hinst2.time_start: return 'before'
    if hinst1.time_complete == hinst2.time_start: return 'meets'
    if hinst1.time_start < hinst2.time_start < hinst1.time_complete < hinst2.time_complete: return 'overlaps'
    if hinst2.time_start < hinst1.time_start < hinst1.time_complete < hinst2.time_complete: return 'during'
    if hinst1.time_start == hinst2.time_start < hinst1.time_complete < hinst2.time_complete: return 'starts'
    if hinst2.time_start < hinst1.time_start < hinst1.time_complete == hinst2.time_complete: return 'finishes'
    if hinst1.time_start == hinst2.time_start and hinst1.time_complete == hinst2.time_complete: return 'equal'
    if hinst1.time_start > hinst2.time_complete: return 'after'
    if hinst1.time_start == hinst2.time_complete: return 'met-by'
    if hinst2.time_start < hinst1.time_start < hinst2.time_complete < hinst1.time_complete: return 'overlapped-by'
    if hinst1.time_start < hinst2.time_start < hinst2.time_complete < hinst1.time_complete: return 'contains'
    if hinst1.time_start == hinst2.time_start < hinst2.time_complete < hinst1.time_complete: return 'started-by'
    if hinst1.time_start < hinst2.time_start < hinst1.time_complete == hinst2.time_complete: return 'finished-by'


def define_point_interval_relation(interval_inst: HierarchicalInstance, point_inst: HierarchicalInstance):
    if point_inst.time_complete <= interval_inst.time_start: return (point_inst, interval_inst)  # before and start
    if interval_inst.time_start < point_inst.time_complete < interval_inst.time_complete: return None
    if interval_inst.time_complete <= point_inst.time_complete: return (interval_inst, point_inst)


def define_points_relation(point1: HierarchicalInstance, point2: HierarchicalInstance):
    if point1.time_complete < point2.time_complete: return (point1, point2)
    if point1.time_complete == point2.time_complete: return None
    if point1.time_complete > point2.time_complete: return (point2, point1)


from src.objects.log.hierarchical_log import HierarchicalLogFactory
from src.objects.log.hierarchical_case import HierarchicalCaseFactory
from src.objects.log.hierarchical_instance import HierarchicalInstanceFactory
from pm4py.objects.log.obj import EventLog


def apply(log: EventLog, hierarchy_level: int = 0):
    hlog = []
    for trace in log:
        hinstances = []
        for event in trace:
            hinstance = HierarchicalInstanceFactory.from_attributes(concept_name=event['concept:name'],
                                                                    concept_instance=event['concept:instance'],
                                                                    time_start=event['time:start'],
                                                                    time_complete=event['time:complete'],
                                                                    hierarchy_level=hierarchy_level)
            hinstances.append(hinstance)
        hcase = HierarchicalCaseFactory.from_hinstances(hinstances=hinstances, concept_name=trace.attributes['concept:name'])
        hlog.append(hcase)
    return HierarchicalLogFactory.from_hcases(hcases=hlog)
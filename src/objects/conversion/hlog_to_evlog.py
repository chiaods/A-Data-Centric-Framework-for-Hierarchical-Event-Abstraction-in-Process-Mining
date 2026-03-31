from src.objects.log.hierarchical_log import HierarchicalLog
from pm4py.objects.log.obj import EventLog, Event, Trace


def apply(hlog: HierarchicalLog) -> EventLog:
    log = []
    for hcase in hlog:
        events = []
        for hinst in hcase:
            start_event = Event({'concept:name': hinst.concept_name,
                                 'concept:instance': hinst.concept_instance,
                                 'lifecycle:transition': 'start',
                                 'time:timestamp': hinst.time_start})
            complete_event = Event({'concept:name': hinst.concept_name,
                                 'concept:instance': hinst.concept_instance,
                                 'lifecycle:transition': 'complete',
                                 'time:timestamp': hinst.time_complete})
            events += [start_event, complete_event]
        sorted_events = sorted(events, key=lambda ev: (ev.get('time:timestamp'), ev.get('concept:instance')))
        trace = Trace(sorted_events, attributes={'concept:name': hcase.concept_name,
                                                 'hierarchy_level': hcase.hierarchy_level})
        log.append(trace)
    return EventLog(log)
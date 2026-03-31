import pm4py
from pm4py.objects.log.obj import EventLog, Event, Trace
import copy



def apply(evlog: EventLog, start_transition:str = 'start', complete_transition:str = 'complete') -> EventLog:
    actinst_trace_lst = []
    for trace in evlog:
        actinst_ids = list({event['concept:instance'] for event in trace})
        actinsts = []
        for actinst_id in actinst_ids:
            events = [event for event in trace if event['concept:instance'] == actinst_id]
            start_event = [event for event in events if event['lifecycle:transition'] == start_transition][0]
            end_event = [event for event in events if event['lifecycle:transition'] == complete_transition][-1]
            actinst = Event({key: start_event[key] for key in start_event if key not in ['time:timestamp', 'lifecycle:transition']})
            actinst['time:start'] = start_event['time:timestamp']
            actinst['time:complete'] = end_event['time:timestamp']
            actinsts.append(actinst)
        actinsts_sorted = sorted(actinsts, key=lambda actinst: actinst['time:start'])
        actinst_trace = Trace(actinsts_sorted, attributes=trace.attributes)
        actinst_trace_lst.append(actinst_trace)
    return EventLog(actinst_trace_lst, attributes=evlog.attributes)


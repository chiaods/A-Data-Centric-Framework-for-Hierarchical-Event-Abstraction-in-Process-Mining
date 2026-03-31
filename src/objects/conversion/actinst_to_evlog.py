from pm4py.objects.log.obj import EventLog, Event, Trace
import copy


def apply(actinst_log: EventLog):
    trace_lst = []
    for actinst_trace in actinst_log:
        ev_lst = []
        for actinst in actinst_trace:
            event1 = Event({key: actinst[key] for key in actinst if key not in ['time:start', 'time:complete']})
            event2 = copy.deepcopy(event1)
            event1['time:timestamp'] = actinst['time:start']
            event1['lifecycle:transition'] = 'start'
            event2['time:timestamp'] = actinst['time:complete']
            event2['lifecycle:transition'] = 'complete'
            ev_lst.extend([event1, event2])
        ev_lst_sorted = sorted(ev_lst, key=lambda x: x['time:timestamp'])
        trace = Trace(ev_lst_sorted, attributes=actinst_trace.attributes)
        trace_lst.append(trace)
    return EventLog(trace_lst, attributes=actinst_log.attributes)

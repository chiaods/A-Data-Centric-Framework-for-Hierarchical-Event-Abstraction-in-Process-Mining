from pm4py.objects.log.obj import Event
from typing import List, Any


def validate_elements_consistency(elements: List[Any], consistent_attr_names: List[str]) -> None:
    """Validate that hierarchical instances have consistent attributes."""

    # Validate consistency across elements
    first = elements[0]
    for i, elem in enumerate(elements[1:], 1):
        for attr in consistent_attr_names:

            if isinstance(elements[0], Event):
                elem_attr_val = elem[attr]
                first_attr_val = first[attr]
            else:
                elem_attr_val = getattr(elem, attr)
                first_attr_val = getattr(first, attr)

            if elem_attr_val != first_attr_val:
                raise ValueError(
                    f"Element {i} has inconsistent '{attr}': "
                    f"expected '{first_attr_val}', got '{elem_attr_val}'"
                )


def validate_time_order(time_start, time_complete) -> None:
    """Validate that start time is before complete time."""
    if time_start > time_complete:
        raise ValueError(
            f"Start time ({time_start}) must be before complete time ({time_complete})"
        )


def validate_required_attrs(elements: List[Any], required_attr_names: List[str]):
    # Check if all hierarchical instances have required attributes
    for i, elem in enumerate(elements):
        missing = set()
        for attr_name in required_attr_names:
            if isinstance(elem, Event) and attr_name not in elem:
                missing.add(attr_name)
            elif getattr(elem, attr_name) is None:
                missing.add(attr_name)
        if missing: raise ValueError(f"Element {i} missing required attributes: {missing}")


def validate_lifecycle_transitions(events: List[Event]):
    start_events = [ev for ev in events if ev['lifecycle:transition'] == 'start']
    complete_events = [ev for ev in events if ev['lifecycle:transition'] == 'complete']

    if len(start_events) != 1:
        raise ValueError(f"Expected exactly 1 start event, found {len(start_events)}")
    if len(complete_events) != 1:
        raise ValueError(f"Expected exactly 1 complete event, found {len(complete_events)}")

    if start_events[0]['time:timestamp'] >= complete_events[0]['time:timestamp']:
        raise ValueError("Start timestamp must be before complete timestamp")
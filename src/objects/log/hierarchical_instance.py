from __future__ import annotations
from typing import Optional, List, Dict, Any, TYPE_CHECKING, Tuple, Union
from pm4py.objects.log.obj import Event
from datetime import datetime
# from .util.util import normalize_attr_name, set_immutable_attribute, enforce_immutability, get_attribute
import copy
from src.objects.log.util.util import normalize_xes_attr_name
from src.objects.log.util import validate

# Conditional import for type hinting self-referencing classes
if TYPE_CHECKING:
    from typing import Self # Python 3.11+
else:
    Self = Any # Fallback for older Python versions


class HierarchicalInstanceFactory:
    @staticmethod
    def from_events(events: List[Event], **kwargs: Any) -> 'HierarchicalInstance':
        """Create a HierarchicalInstance from a list of events."""
        if not events:
            raise ValueError("Event list cannot be empty")

        HierarchicalInstanceFactory._validate_events(events, kwargs)

        hinstance = HierarchicalInstance.__new__(HierarchicalInstance)
        hinstance._init_base()
        hinstance._init_from_events(events, kwargs)
        return hinstance

    @staticmethod
    def from_attributes(concept_name: Optional[str] = None,
                        time_start: Optional[datetime] = None,
                        time_complete: Optional[datetime] = None,
                        concept_instance: Optional[str] = None,
                        case_concept_name: Optional[str] = None,
                        hierarchy_level: Optional[int] = None,
                        **kwargs) -> 'HierarchicalInstance':
        """Create a HierarchicalInstance from direct attributes."""
        if time_start and time_complete:
            validate.validate_time_order(time_start, time_complete)

        hinstance = HierarchicalInstance.__new__(HierarchicalInstance)
        hinstance._init_base()
        hinstance._init_from_attributes(
            time_start, time_complete, concept_name, concept_instance,
            case_concept_name, hierarchy_level, kwargs
        )
        return hinstance

    @staticmethod
    def from_hinstances(hinstances: List['HierarchicalInstance'],
                        concept_name: Optional[str] = None,
                        concept_instance: Optional[str] = None,
                        **kwargs) -> 'HierarchicalInstance':
        """Create a HierarchicalInstance from other HierarchicalInstance objects."""

        if not hinstances:
            raise ValueError("HierarchicalInstance list cannot be empty")

        HierarchicalInstanceFactory._validate_hinstances(hinstances)

        hinst = HierarchicalInstance.__new__(HierarchicalInstance)
        hinst._init_base()
        hinst._init_from_hinstances(hinstances, concept_name, concept_instance, kwargs)
        return hinst

    @staticmethod
    def _validate_events(events: List[Event], kwargs: Dict[str, Any]) -> None:
        """Validate a list of events for creating a HierarchicalInstance."""

        validate.validate_required_attrs(events, ['concept:instance', 'concept:name',
                                                  'lifecycle:transition', 'time:timestamp'])

        consistent_attr_names = ['concept:instance', 'concept:name']
        if 'case_concept_name' in events[0]:
            consistent_attr_names.append('case:concept:name')

        validate.validate_elements_consistency(events, consistent_attr_names)

        # Validate consistency across events for the additional attributes
        for i, event in enumerate(events):
            for attr in kwargs:
                if event.get(attr) != kwargs[attr]:
                    raise ValueError(
                        f"Event {i} has inconsistent extra attribute '{attr}': expected '{kwargs[attr]}', got '{event.get(attr)}'"
                    )

        validate.validate_lifecycle_transitions(events)

    @staticmethod
    def _validate_hinstances(hinstances: List['HierarchicalInstance']) -> None:
        validate.validate_required_attrs(hinstances, ['concept:instance', 'concept:name', 'time:start',
                                                      'time:complete', 'hierarchy:level'])
        validate.validate_elements_consistency(hinstances, ['hierarchy_level', 'case_concept_name'])

class HierarchicalInstance:
    """
    Represents an instance of an execution, which can be derived from:
    1. Direct attributes.
    2. A strictly validated list of events (all same concept:instance, concept:name, with start/complete lifecycle).
    3. A list of other HierarchicalInstance objects.
    """

    # Mapping between external and internal attribute names
    _ATTR_NAME_MAPPING = {
        'concept:name': 'concept_name',
        'concept:instance': 'concept_instance',
        'case:concept:name': 'case_concept_name',
        'time:start': 'time_start',
        'time:complete': 'time_complete',
        'hierarchy:level': 'hierarchy_level'
    }

    def _init_base(self):
        """Initialize base attributes."""
        super().__init__()

        # Core attributes
        self.concept_instance: Optional[str] = None
        self.concept_name: Optional[str] = None
        self.case_concept_name: Optional[str] = None
        self.time_start: Optional[datetime] = None
        self.time_complete: Optional[datetime] = None
        self.hierarchy_level: Optional[int] = None
        self._extra_attributes: Dict[str, Any] = {} # ToDo: is it correct?

        # Internal attributes
        self._constituting_elems: Union[List[Event], List[HierarchicalInstance]] = []

    def _init_from_events(self, events: List[Event], extra_attrs: Dict[str, Any]):
        """Initialize from a validated list of events."""
        # Set core attributes from events
        first_event = events[0]
        self.concept_name = first_event['concept:name']
        self.concept_instance = first_event['concept:instance']

        if 'case:concept:name' in first_event:
            self.case_concept_name = first_event['case:concept:name']

        # Extract timestamps
        start_event = next(e for e in events if e['lifecycle:transition'] == 'start')
        complete_event = next(e for e in events if e['lifecycle:transition'] == 'complete')

        self.time_start = start_event['time:timestamp']
        self.time_complete = complete_event['time:timestamp']
        self.hierarchy_level = 0  # Events are always level 0

        # Store constituting elements
        self._constituting_elems = sorted(events, key=lambda e: e['time:timestamp'])

        # Set extra attributes
        for name, value in extra_attrs.items():
            setattr(self, name, value)

    def _init_from_hinstances(self, hinstances: List['HierarchicalInstance'],
                              concept_name: Optional[str],
                              concept_instance: Optional[str],
                              extra_attrs: Dict[str, Any]):
        """Initialize from hierarchical instances."""
        # Calculate derived attributes
        time_start = min(hinst.time_start for hinst in hinstances if hinst.time_start)
        time_complete = max(hinst.time_complete for hinst in hinstances if hinst.time_complete)
        hierarchy_level = hinstances[0].hierarchy_level + 1

        # Set attributes
        if concept_name: self.concept_name = concept_name
        if concept_instance: self.concept_instance = concept_instance

        self.case_concept_name = hinstances[0].case_concept_name
        self.time_start = time_start
        self.time_complete = time_complete
        self.hierarchy_level = hierarchy_level

        # Store constituting elements
        self._constituting_elems = list(hinstances)

        # Set extra attributes
        for name, value in extra_attrs.items():
            setattr(self, name, value)

    def _init_from_attributes(self, time_start: Optional[datetime],
                              time_complete: Optional[datetime],
                              concept_name: Optional[str],
                              concept_instance: Optional[str],
                              case_concept_name: Optional[str],
                              hierarchy_level: Optional[int],
                              extra_attrs: Dict[str, Any]):
        """Initialize from direct attributes."""
        if time_start: self.time_start = time_start
        if time_complete: self.time_complete = time_complete
        if concept_name: self.concept_name = concept_name
        if concept_instance: self.concept_instance = concept_instance
        if case_concept_name: self.case_concept_name = case_concept_name
        if hierarchy_level is not None: self.hierarchy_level = hierarchy_level

        # Set extra attributes
        for name, value in extra_attrs.items():
            # self._set_extra_attr(name, value)
            setattr(self, name, value)

    @property
    def constituting_elements(self) -> Union[List[Event], List['HierarchicalInstance']]:
        """Get the elements that constitute this instance (events or sub-instances)."""
        return self._constituting_elems.copy()

    @property
    def duration(self) -> Optional[float]:
        """Duration in seconds between start and complete times."""
        if self.time_start and self.time_complete:
            return (self.time_complete - self.time_start).total_seconds()
        return None

    def update_case_concept_name(self, new_case_concept: str):
        self.case_concept_name = new_case_concept

    def __deepcopy__(self, memo):
        """Custom deep copy implementation."""
        if id(self) in memo:
            return memo[id(self)]

        new_obj = self.__class__.__new__(self.__class__)
        memo[id(self)] = new_obj

        # Copy all attributes
        for k, v in self.__dict__.items():
            if k in ('_immutable_attrs', '_extra_attributes', '_constituting_elems'):
                new_obj.__dict__[k] = copy.deepcopy(v, memo)
            else:
                try:
                    new_obj.__dict__[k] = copy.deepcopy(v, memo)
                except RecursionError:
                    new_obj.__dict__[k] = copy.copy(v)

        return new_obj

    def __repr__(self) -> str:
        start_str = self.time_start.isoformat() if self.time_start else 'N/A'
        complete_str = self.time_complete.isoformat() if self.time_complete else 'N/A'

        return (
            f"HierarchicalInstance("
            f"concept_instance='{self.concept_instance}', "
            f"concept_name='{self.concept_name}', "
            f"time_start='{start_str}', "
            f"time_complete='{complete_str}', "
            f"case_concept_name='{self.case_concept_name}', "
            f"hierarchy_level={self.hierarchy_level})"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, HierarchicalInstance):
            return False
        return (
                self.concept_instance == other.concept_instance and
                self.concept_name == other.concept_name and
                self.case_concept_name == other.case_concept_name and
                self.time_start == other.time_start and
                self.time_complete == other.time_complete and
                self.hierarchy_level == other.hierarchy_level
        )

    def __hash__(self) -> int:
        """Hash based on immutable identifying attributes."""
        return hash((
            self.concept_instance,
            self.concept_name,
            self.case_concept_name,
            self.hierarchy_level
        ))

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation for serialization."""
        result = {
            "concept:instance": self.concept_instance,
            "concept:name": self.concept_name,
            "time:start": self.time_start,
            "time:complete": self.time_complete,
            "case:concept:name": self.case_concept_name,
            "hierarchy:level": self.hierarchy_level
        }

        # Add extra attributes
        result.update(self._extra_attributes)

        # Add constituting elements info
        if len(self._constituting_elems) == 0:
            if isinstance(self, Event):
                result["element_type"] = "events"
                result["elements"] = [self.event_id]
            else:
                result["element_type"] = "hierarchical_instances"
                result["elements"] = [self.concept_instance]
        elif isinstance(self._constituting_elems[0], Event):
            result["element_type"] = "events"
            result["elements"] = [event.event_id for event in self._constituting_elems]
        else:
            result["element_type"] = "hierarchical_instances"
            result["elements"] = [hinst.concept_instance for hinst in self._constituting_elems]

        return result

    def __getattr__(self, attr_name: str):
        normalized_attr_name = attr_name.replace(':', '_')
        return object.__getattribute__(self, normalized_attr_name)



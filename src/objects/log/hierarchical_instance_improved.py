"""
Hierarchical instance implementation for event log analysis.
"""

from __future__ import annotations
from typing import Optional, List, Dict, Any, TYPE_CHECKING, Union
from pm4py.objects.log.obj import Event
from datetime import datetime
from .util import ImmutableMixin, AttributeNormalizer, Validator, ValidationError
import copy

if TYPE_CHECKING:
    from typing import Self
else:
    Self = Any


class HierarchicalInstanceFactory:
    """Factory for creating HierarchicalInstance objects."""
    
    @staticmethod
    def from_events(events: List[Event], **kwargs) -> 'HierarchicalInstance':
        """Create a HierarchicalInstance from a list of events."""
        Validator.validate_events(events)
        kwargs = AttributeNormalizer.normalize_kwargs(kwargs)
        
        instance = HierarchicalInstance.__new__(HierarchicalInstance)
        instance._init_base()
        instance._init_from_events(events, kwargs)
        instance._freeze()
        return instance
    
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
            Validator.validate_time_order(time_start, time_complete)
        
        kwargs = AttributeNormalizer.normalize_kwargs(kwargs)
        
        instance = HierarchicalInstance.__new__(HierarchicalInstance)
        instance._init_base()
        instance._init_from_attributes(
            time_start, time_complete, concept_name, concept_instance,
            case_concept_name, hierarchy_level, kwargs
        )
        instance._freeze()
        return instance
    
    @staticmethod
    def from_hinstances(hinstances: List['HierarchicalInstance'],
                       concept_name: Optional[str] = None,
                       concept_instance: Optional[str] = None,
                       **kwargs) -> 'HierarchicalInstance':
        """Create a HierarchicalInstance from other HierarchicalInstance objects."""
        Validator.validate_hinstances_consistency(hinstances)
        kwargs = AttributeNormalizer.normalize_kwargs(kwargs)
        
        instance = HierarchicalInstance.__new__(HierarchicalInstance)
        instance._init_base()
        instance._init_from_hinstances(hinstances, concept_name, concept_instance, kwargs)
        instance._freeze()
        return instance


class HierarchicalInstance(ImmutableMixin):
    """
    Represents an instance of an execution in a hierarchical event log.
    
    Can be created from:
    1. A list of validated events (same concept:instance, concept:name, with start/complete lifecycle)
    2. Direct attributes
    3. A list of other HierarchicalInstance objects (for hierarchical composition)
    """
    
    def __init__(self, **kwargs):
        """
        Deprecated direct constructor. Use HierarchicalInstanceFactory instead.
        
        This constructor is kept for backward compatibility but should be avoided
        in new code as it doesn't enforce proper validation patterns.
        """
        # Legacy constructor logic - simplified
        super().__init__()
        self._init_base()
        
        # Handle legacy parameters
        events = kwargs.pop('events', None)
        hinstances = kwargs.pop('hinstances', None)
        
        if events:
            self._init_from_events(events, kwargs)
        elif hinstances:
            concept_name = kwargs.pop('concept_name', None)
            concept_instance = kwargs.pop('concept_instance', None)
            self._init_from_hinstances(hinstances, concept_name, concept_instance, kwargs)
        else:
            # Direct attributes
            time_start = kwargs.pop('time_start', None)
            time_complete = kwargs.pop('time_complete', None)
            concept_name = kwargs.pop('concept_name', None)
            concept_instance = kwargs.pop('concept_instance', None)
            case_concept_name = kwargs.pop('case_concept_name', None)
            hierarchy_level = kwargs.pop('hierarchy_level', None)
            
            self._init_from_attributes(
                time_start, time_complete, concept_name, concept_instance,
                case_concept_name, hierarchy_level, kwargs
            )
        
        self._freeze()
    
    # def _init_base(self):
    #     """Initialize base attributes."""
    #     super().__init__()
    #
    #     # Core attributes
    #     self.concept_instance: Optional[str] = None
    #     self.concept_name: Optional[str] = None
    #     self.case_concept_name: Optional[str] = None
    #     self.time_start: Optional[datetime] = None
    #     self.time_complete: Optional[datetime] = None
    #     self.hierarchy_level: Optional[int] = None
    #
    #     # Internal attributes
    #     self._constituting_elems: Union[List[Event], List[HierarchicalInstance]] = []
    #
    # def _init_from_events(self, events: List[Event], extra_attrs: Dict[str, Any]):
    #     """Initialize from a validated list of events."""
    #     # Set core attributes from events
    #     first_event = events[0]
    #     self._make_immutable('concept_name', first_event['concept:name'])
    #     self._make_immutable('concept_instance', first_event['concept:instance'])
    #     self._make_immutable('case_concept_name', first_event['case:concept:name'])
    #
    #     # Extract timestamps
    #     start_event = next(e for e in events if e['lifecycle:transition'] == 'start')
    #     complete_event = next(e for e in events if e['lifecycle:transition'] == 'complete')
    #
    #     self._make_immutable('time_start', start_event['time:timestamp'])
    #     self._make_immutable('time_complete', complete_event['time:timestamp'])
    #     self._make_immutable('hierarchy_level', 0)  # Events are always level 0
    #
    #     # Store constituting elements
    #     self._constituting_elems = sorted(events, key=lambda e: e['time:timestamp'])
    #
    #     # Set extra attributes
    #     for name, value in extra_attrs.items():
    #         self._set_extra_attr(name, value)
    
    def _init_from_hinstances(self, hinstances: List['HierarchicalInstance'],
                             concept_name: Optional[str],
                             concept_instance: Optional[str],
                             extra_attrs: Dict[str, Any]):
        """Initialize from hierarchical instances."""
        # Calculate derived attributes
        time_start = min(h.time_start for h in hinstances if h.time_start)
        time_complete = max(h.time_complete for h in hinstances if h.time_complete)
        hierarchy_level = hinstances[0].hierarchy_level + 1
        
        # Set attributes
        if concept_name:
            self._make_immutable('concept_name', concept_name)
        if concept_instance:
            self._make_immutable('concept_instance', concept_instance)
        
        self._make_immutable('case_concept_name', hinstances[0].case_concept_name)
        self._make_immutable('time_start', time_start)
        self._make_immutable('time_complete', time_complete)
        self._make_immutable('hierarchy_level', hierarchy_level)
        
        # Store constituting elements
        self._constituting_elems = list(hinstances)
        
        # Set extra attributes
        for name, value in extra_attrs.items():
            self._set_extra_attr(name, value)
    
    # def _init_from_attributes(self, time_start: Optional[datetime],
    #                          time_complete: Optional[datetime],
    #                          concept_name: Optional[str],
    #                          concept_instance: Optional[str],
    #                          case_concept_name: Optional[str],
    #                          hierarchy_level: Optional[int],
    #                          extra_attrs: Dict[str, Any]):
    #     """Initialize from direct attributes."""
    #     if time_start:
    #         self._make_immutable('time_start', time_start)
    #     if time_complete:
    #         self._make_immutable('time_complete', time_complete)
    #     if concept_name:
    #         self._make_immutable('concept_name', concept_name)
    #     if concept_instance:
    #         self._make_immutable('concept_instance', concept_instance)
    #     if case_concept_name:
    #         self._make_immutable('case_concept_name', case_concept_name)
    #     if hierarchy_level is not None:
    #         self._make_immutable('hierarchy_level', hierarchy_level)
    #
    #     # Set extra attributes
    #     for name, value in extra_attrs.items():
    #         self._set_extra_attr(name, value)
    #
    # @property
    # def constituting_elements(self) -> Union[List[Event], List['HierarchicalInstance']]:
    #     """Get the elements that constitute this instance (events or sub-instances)."""
    #     return self._constituting_elems.copy()
    #
    # @property
    # def is_atomic(self) -> bool:
    #     """True if this instance is composed of events (atomic), False if composed of sub-instances."""
    #     return len(self._constituting_elems) > 0 and isinstance(self._constituting_elems[0], Event)
    #
    # @property
    # def duration(self) -> Optional[float]:
    #     """Duration in seconds between start and complete times."""
    #     if self.time_start and self.time_complete:
    #         return (self.time_complete - self.time_start).total_seconds()
    #     return None
    
    # def __deepcopy__(self, memo):
    #     """Custom deep copy implementation."""
    #     if id(self) in memo:
    #         return memo[id(self)]
    #
    #     new_obj = self.__class__.__new__(self.__class__)
    #     memo[id(self)] = new_obj
    #
    #     # Copy all attributes
    #     for k, v in self.__dict__.items():
    #         if k in ('_immutable_attrs', '_extra_attributes', '_constituting_elems'):
    #             new_obj.__dict__[k] = copy.deepcopy(v, memo)
    #         else:
    #             try:
    #                 new_obj.__dict__[k] = copy.deepcopy(v, memo)
    #             except RecursionError:
    #                 new_obj.__dict__[k] = copy.copy(v)
    #
    #     return new_obj
    
    # def __repr__(self) -> str:
    #     start_str = self.time_start.isoformat() if self.time_start else 'N/A'
    #     complete_str = self.time_complete.isoformat() if self.time_complete else 'N/A'
    #
    #     return (
    #         f"HierarchicalInstance("
    #         f"concept_instance='{self.concept_instance}', "
    #         f"concept_name='{self.concept_name}', "
    #         f"time_start='{start_str}', "
    #         f"time_complete='{complete_str}', "
    #         f"case_concept_name='{self.case_concept_name}', "
    #         f"hierarchy_level={self.hierarchy_level})"
    #     )
    #
    # def __eq__(self, other: object) -> bool:
    #     if not isinstance(other, HierarchicalInstance):
    #         return False
    #     return (
    #         self.concept_instance == other.concept_instance and
    #         self.concept_name == other.concept_name and
    #         self.case_concept_name == other.case_concept_name and
    #         self.time_start == other.time_start and
    #         self.time_complete == other.time_complete and
    #         self.hierarchy_level == other.hierarchy_level
    #     )
    #
    # def __hash__(self) -> int:
    #     """Hash based on immutable identifying attributes."""
    #     return hash((
    #         self.concept_instance,
    #         self.concept_name,
    #         self.case_concept_name,
    #         self.hierarchy_level
    #     ))
    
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
        if self.is_atomic:
            result["element_type"] = "events"
            result["element_count"] = len(self._constituting_elems)
        else:
            result["element_type"] = "hierarchical_instances"
            result["sub_instances"] = [h.concept_instance for h in self._constituting_elems]
        
        return result

from __future__ import annotations
from src.objects.log.hierarchical_case import HierarchicalCase
from src.objects.log.hierarchical_instance import HierarchicalInstance
from typing import Optional, List, Dict, Iterator, Any
# from src.objects.log.util.util import ImmutableMixin
from collections import defaultdict


class HierarchicalLogFactory:
    """Factory for creating HierarchicalLog objects."""

    @staticmethod
    def from_hcases(hcases: List[HierarchicalCase],
                    hierarchy_level: Optional[int] = None,
                    **kwargs) -> 'HierarchicalLog':
        """Create a HierarchicalLog from cases."""
        if not hcases:
            raise ValueError("Cannot create log from empty case list")

        log = HierarchicalLog.__new__(HierarchicalLog)
        log._init_base()
        log._init_from_hcases(hcases, hierarchy_level, kwargs)
        return log

    @staticmethod
    def from_hinst_stream(hinstance_stream: List[HierarchicalInstance],
                             hierarchy_level: Optional[int] = None,
                             **kwargs) -> 'HierarchicalLog':
        """Create a HierarchicalLog from a stream of instances."""
        if not hinstance_stream:
            raise ValueError("Cannot create log from empty instance stream")

        # Validator.validate_hinstances_consistency(hinstance_stream)
        log = HierarchicalLog.__new__(HierarchicalLog)
        log._init_base()
        log._init_from_hinstance_stream(hinstance_stream, hierarchy_level, kwargs)
        return log

class HierarchicalLog:
    """
    Represents a hierarchical event log as a set of HierarchicalCase objects.
    All cases within a HierarchicalLog must belong to the same hierarchical level.
    """

    _ATTR_NAME_MAPPING = {
        'hierarchy:level': 'hierarchy_level'
    }

    def __init__(self, hierarchy_level: Optional[int] = None):
        """
        Create an empty HierarchicalLog.

        For creating logs with data, use HierarchicalLogFactory instead.
        This constructor only creates empty logs with optional hierarchy level.

        Args:
            hierarchy_level: Optional hierarchy level for the log
        """
        super().__init__()
        self._init_base()

        if hierarchy_level is not None: #synchronize
            setattr(self, 'hierarchy_level', hierarchy_level)

        # self._freeze()

    def _init_base(self):
        """Initialize base attributes."""
        self.hierarchy_level: Optional[int] = None
        self._hcase_map: Dict[str, HierarchicalCase] = {}

    def _init_from_hinstance_stream(self, hinstance_stream: List[HierarchicalInstance],
                                    hierarchy_level: Optional[int],
                                   extra_attrs: Dict[str, Any]):
        """Initialize from a stream of hierarchical instances."""
        # ToDo: validation should be in factory
        # self._validate_instance_consistency(hinstance_stream)

        # # Validate all instances have case_concept_name
        # for i, hinst in enumerate(hinstance_stream):
        #     if not hinst.case_concept_name:
        #         raise ValidationError(f"Instance {i} missing case_concept_name")

        # Synchronize hierarchy level TODo: Sync
        # first_level = hinstance_stream[0].hierarchy_level
        # if hierarchy_level is not None:
        #     if first_level is not None and first_level != hierarchy_level:
        #         raise ValidationError(
        #             f"Provided hierarchy_level {hierarchy_level} conflicts with "
        #             f"instance hierarchy_level {first_level}"
        #         )
        #     self._make_immutable('hierarchy_level', hierarchy_level)
        # elif first_level is not None:
        #     self._make_immutable('hierarchy_level', first_level)

        # Group instances by case

        hcase_instances = defaultdict(list)
        for hinst in hinstance_stream:
            hcase_id = hinst.case_concept_name
            hcase_instances[hcase_id].append(hinst)

        # Create cases from instance groups
        from .hierarchical_case import HierarchicalCaseFactory
        hcases = []
        for hcase_id, hinstances in hcase_instances.items():
            hcase = HierarchicalCaseFactory.from_hinstances(
                hinstances, concept_name=hcase_id
            )
            hcases.append(hcase)

        self._init_from_hcases(hcases, hierarchy_level, extra_attrs)

    # def _initiate_from_hcases(self, hcases: List[HierarchicalCase]):
    #     self._validate_hcase_consistency(hcases)
    #     self._synchronize_attributes(hcases)
    #     self._validate_uniqueness(hcases)
    #     for hcase in hcases:
    #         self.hcases.append(hcase)
    #         self.hcase_map[hcase.concept_name] = hcase

    def _init_from_hcases(self, hcases: List[HierarchicalCase],
                          hierarchy_level: int,
                         extra_attrs: Dict[str, Any]):
        """Initialize from a list of hierarchical cases."""
        # self._validate_hcase_consistency(hcases) #ToDo
        # self._synchronize_attributes(hcases, hierarchy_level) #ToDo
        # self._validate_uniqueness(hcases) #ToDo

        # Add cases to the log
        for hcase in hcases:
            # self.hcases.append(hcase)
            self._hcase_map[hcase.concept_name] = hcase
        # Set extra attributes
        for name, value in extra_attrs.items():
            setattr(self, name, value)

    @property
    def hcases(self) -> List[HierarchicalCase]:
        """Get all hierarchical cases in the log."""
        return list(self._hcase_map.values())

    @property
    def hcase_map(self) -> Dict[str, HierarchicalCase]:
        """Get mapping from case concept names to cases (defensive copy)."""
        return self._hcase_map.copy()

    @property
    def all_hinstances(self) -> List[HierarchicalInstance]:
        """Get all instances from all cases."""
        instances = []
        for hcase in self._hcase_map.values():
            instances.extend(hcase.hinstances)
        return instances

    @property
    def hinstance_count(self) -> int:
        """Get total number of instances across all cases."""
        return sum(len(hcase.hinstances) for hcase in self._hcase_map.values())

    @property
    def hcase_count(self) -> int:
        """Get number of cases in the log."""
        return len(self._hcase_map)

    def get_hcase(self, concept_name: str) -> Optional[HierarchicalCase]:
        """Get a case by concept name."""
        return self._hcase_map.get(concept_name)

    def __len__(self):
        return len(self.hcase_map)

    # def get_hinstance(self, concept_instance: str) -> Optional[HierarchicalInstance]:
    #     """Get an instance by concept_instance across all cases."""
    #     for hcase in self._hcase_map.values():
    #         for hinst in hcase.hinstances:
    #             if hinst.concept_instance == concept_instance:
    #                 return hinst
    #     return None
    #
    # def get_hinstances_by_concept_name(self, concept_name: str) -> List[HierarchicalInstance]:
    #     """Get all instances with a specific concept name."""
    #     instances = []
    #     for hcase in self._hcase_map.values():
    #         for hinst in hcase.hinstances:
    #             if hinst.concept_name == concept_name:
    #                 instances.append(hinst)
    #     return instances

    # def _synchronize_attributes(self, hcases: List[HierarchicalCase]) -> None:
    #     """
    #     Synchronizes the log's level attribute with the first case's level.
    #
    #     Args:
    #         first_case: The first HierarchicalCase object to synchronize with.
    #
    #     Raises:
    #         ValueError: If the log's existing level conflicts with the case's level.
    #     """
    #     if self.hierarchy_level is None and hcases[0].hierarchy_level is None:
    #         raise ValueError(f"Hierarchical level is missing from attributes and hierarchical cases")
    #     if self.hierarchy_level is None:
    #         self.hierarchy_level = hcases[0].hierarchy_level
    #     elif self.hierarchy_level is not None:
    #         if hcases[0].hierarchy_level is not None:
    #             if self.hierarchy_level != hcases[0].hierarchy_level:
    #                 raise ValueError(f"Hierarchical level provided is inconsistent with hierarchical level from hierarchical cases")
    #         else:
    #             for hinst in hcases:
    #                 enforce_immutability(hinst, 'hierarchy:level', self.hierarchy_level, hinst._immutable_attrs, {})

    # def _validate_hcase_consistency(self, hcases: List[HierarchicalCase]) -> None:
    #     """Validate _validate_hcase_consistency cases before adding them to the log."""
    #     if any(hcase.hierarchy_level != hcases[0].hierarchy_level for hcase in hcases[1:]):
    #         raise ValueError("All hierarchical cases must have the same level")

    # def _validate_instance_consistency(self, hinstance_stream: List[HierarchicalInstance]) -> None:
    #     """Validate _validate_hcase_consistency cases before adding them to the log."""
    #     if any(hinstance.hierarchy_level != hinstance_stream[0].hierarchy_level for hinstance in hinstance_stream[1:]):
    #         raise ValueError("All hierarchical instances must have the same level")
    #
    # def _validate_uniqueness(self, hcases: List[HierarchicalCase]):
    #     if len(hcases) != len(set(hcases)) or len(hcases) != len({hcase.concept_name for hcase in hcases}):
    #         raise ValueError("Duplicate hierarchical cases found. Hierarchical cases in a log must be unique by ID.")
    #
    #     hinstances = [hinstance for hcase in hcases for hinstance in hcase.hinstances]
    #     if len(hinstances) != len(set(hinstances)) or len(hinstances) != len({hinst.concept_instance for hinst in hinstances}):
    #         raise ValueError("Duplicate hierarchical instances found. Hierarchical instances in a log must be unique by ID.")
    #
    # def _set_immutable(self, attr: str, value):
    #     """For backward compatibility"""
    #     set_immutable_attribute(self, attr, value, self._immutable_attrs, self._extra_attributes)
    #
    # def __getattr__(self, name):
    #     """Use object.__getattribute__ to access _extra_attributes safely"""
    #     try:
    #         # First try to get internal attributes
    #         if name.startswith('_'):
    #             return object.__getattribute__(self, name)
    #
    #         # Then try regular attributes
    #         try:
    #             return object.__getattribute__(self, name)
    #         except AttributeError:
    #             # Finally try extra attributes
    #             extra_attrs = object.__getattribute__(self, '_extra_attributes')
    #             if name in extra_attrs:
    #                 return extra_attrs[name]
    #             raise
    #     except AttributeError:
    #         raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def __iter__(self) -> Iterator[HierarchicalCase]:
        return iter(self._hcase_map.values())

    # def __len__(self) -> int:
    #     """Number of cases in the log."""
    #     return len(self._hcase_map)

    # def __contains__(self, item) -> bool:
    #     """Check if case concept name or case object is in the log."""
    #     if isinstance(item, str):
    #         return item in self._hcase_map
    #     elif isinstance(item, HierarchicalCase):
    #         return item in self._hcase_map.values()
    #     return False
    #
    # def __getitem__(self, concept_name: str) -> HierarchicalCase:
    #     """Get case by concept name (raises KeyError if not found)."""
    #     if concept_name not in self._hcase_map:
    #         raise KeyError(f"Case '{concept_name}' not found in log")
    #     return self._hcase_map[concept_name]

    def __str__(self) -> str:
        level_str = f", hierarchy_level={self.hierarchy_level}" if self.hierarchy_level is not None else ""
        return (
            f"HierarchicalLog("
            f"case_count={self.case_count}, "
            f"instance_count={self.instance_count}"
            f"{level_str})"
        )

    def __repr__(self) -> str:
        return self.__str__()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, HierarchicalLog):
            return False
        return (
                self.hierarchy_level == other.hierarchy_level and
                set(self._hcase_map.keys()) == set(other._hcase_map.keys()) and
                all(self._hcase_map[k] == other._hcase_map[k] for k in self._hcase_map)
        )

    def __hash__(self) -> int:
        """Hash based on hierarchy level and case names."""
        return hash((self.hierarchy_level, tuple(sorted(self._hcase_map.keys()))))

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = {
            "hierarchy:level": self.hierarchy_level,
            "case_count": self.case_count,
            "instance_count": self.instance_count,
            "cases": {name: hcase.to_dict() for name, hcase in self._hcase_map.items()},
            "statistics": self.get_statistics()
        }

        # Add extra attributes
        result.update(self._extra_attributes)

        return result

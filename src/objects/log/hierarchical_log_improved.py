"""
Hierarchical log implementation representing a collection of hierarchical cases.
"""

from __future__ import annotations
from typing import Optional, List, Dict, Iterator, Any
from .hierarchical_case import HierarchicalCase
from .hierarchical_instance import HierarchicalInstance
from .util import ImmutableMixin, AttributeNormalizer, Validator, ValidationError


class HierarchicalLogFactory:
    """Factory for creating HierarchicalLog objects."""
    
    @staticmethod
    def from_cases(hcases: List[HierarchicalCase],
                  hierarchy_level: Optional[int] = None,
                  **kwargs) -> 'HierarchicalLog':
        """Create a HierarchicalLog from cases."""
        if not hcases:
            raise ValidationError("Cannot create log from empty case list")
        
        kwargs = AttributeNormalizer.normalize_kwargs(kwargs)
        
        log = HierarchicalLog.__new__(HierarchicalLog)
        log._init_base()
        log._init_from_cases(hcases, hierarchy_level, kwargs)
        log._freeze()
        return log
    
    @staticmethod
    def from_instance_stream(hinstance_stream: List[HierarchicalInstance],
                           hierarchy_level: Optional[int] = None,
                           **kwargs) -> 'HierarchicalLog':
        """Create a HierarchicalLog from a stream of instances."""
        if not hinstance_stream:
            raise ValidationError("Cannot create log from empty instance stream")
        
        Validator.validate_hinstances_consistency(hinstance_stream)
        kwargs = AttributeNormalizer.normalize_kwargs(kwargs)
        
        log = HierarchicalLog.__new__(HierarchicalLog)
        log._init_base()
        log._init_from_instance_stream(hinstance_stream, hierarchy_level, kwargs)
        log._freeze()
        return log


class HierarchicalLog(ImmutableMixin):
    """
    Represents a hierarchical event log as a collection of HierarchicalCase objects.
    
    All cases within a HierarchicalLog must belong to the same hierarchical level.
    Provides efficient access to cases and instances through various interfaces.
    """
    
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
        
        if hierarchy_level is not None:
            self._make_immutable('hierarchy_level', hierarchy_level)
        
        self._freeze()
    
    def _init_base(self):
        """Initialize base attributes."""
        self.hierarchy_level: Optional[int] = None
        self._hcase_map: Dict[str, HierarchicalCase] = {}
    
    def _init_from_cases(self, hcases: List[HierarchicalCase],
                        hierarchy_level: Optional[int],
                        extra_attrs: Dict[str, Any]):
        """Initialize from a list of hierarchical cases."""
        # Validate case consistency
        self._validate_case_consistency(hcases)
        
        # Synchronize hierarchy level
        self._synchronize_hierarchy_level(hcases, hierarchy_level)
        
        # Validate uniqueness
        self._validate_case_uniqueness(hcases)
        
        # Add cases to the log
        for hcase in hcases:
            self._hcase_map[hcase.concept_name] = hcase
        
        # Set extra attributes
        for name, value in extra_attrs.items():
            self._set_extra_attr(name, value)
    
    def _init_from_instance_stream(self, hinstance_stream: List[HierarchicalInstance],
                                  hierarchy_level: Optional[int],
                                  extra_attrs: Dict[str, Any]):
        """Initialize from a stream of hierarchical instances."""
        # Validate all instances have case_concept_name
        for i, hinst in enumerate(hinstance_stream):
            if not hinst.case_concept_name:
                raise ValidationError(f"Instance {i} missing case_concept_name")
        
        # Synchronize hierarchy level
        first_level = hinstance_stream[0].hierarchy_level
        if hierarchy_level is not None:
            if first_level is not None and first_level != hierarchy_level:
                raise ValidationError(
                    f"Provided hierarchy_level {hierarchy_level} conflicts with "
                    f"instance hierarchy_level {first_level}"
                )
            self._make_immutable('hierarchy_level', hierarchy_level)
        elif first_level is not None:
            self._make_immutable('hierarchy_level', first_level)
        
        # Group instances by case
        case_instances = {}
        for hinst in hinstance_stream:
            case_id = hinst.case_concept_name
            if case_id not in case_instances:
                case_instances[case_id] = []
            case_instances[case_id].append(hinst)
        
        # Create cases from instance groups
        from .hierarchical_case import HierarchicalCaseFactory
        for case_id, instances in case_instances.items():
            hcase = HierarchicalCaseFactory.from_instances(
                instances, concept_name=case_id
            )
            self._hcase_map[case_id] = hcase
        
        # Set extra attributes
        for name, value in extra_attrs.items():
            self._set_extra_attr(name, value)
    
    def _validate_case_consistency(self, hcases: List[HierarchicalCase]):
        """Validate that all cases have consistent hierarchy levels."""
        if not hcases:
            return
        
        first_level = hcases[0].hierarchy_level
        for i, hcase in enumerate(hcases[1:], 1):
            if hcase.hierarchy_level != first_level:
                raise ValidationError(
                    f"Case {i} has inconsistent hierarchy_level: "
                    f"expected {first_level}, got {hcase.hierarchy_level}"
                )
    
    def _synchronize_hierarchy_level(self, hcases: List[HierarchicalCase],
                                    hierarchy_level: Optional[int]):
        """Synchronize log hierarchy level with cases."""
        if not hcases:
            if hierarchy_level is not None:
                self._make_immutable('hierarchy_level', hierarchy_level)
            return
        
        first_case_level = hcases[0].hierarchy_level
        
        if hierarchy_level is not None:
            if first_case_level is not None and first_case_level != hierarchy_level:
                raise ValidationError(
                    f"Provided hierarchy_level {hierarchy_level} conflicts with "
                    f"case hierarchy_level {first_case_level}"
                )
            self._make_immutable('hierarchy_level', hierarchy_level)
        elif first_case_level is not None:
            self._make_immutable('hierarchy_level', first_case_level)
        else:
            raise ValidationError(
                "hierarchy_level must be provided or available from cases"
            )
    
    def _validate_case_uniqueness(self, hcases: List[HierarchicalCase]):
        """Validate that all cases have unique concept names."""
        case_names = [hcase.concept_name for hcase in hcases]
        if len(case_names) != len(set(case_names)):
            duplicates = [name for name in set(case_names) if case_names.count(name) > 1]
            raise ValidationError(f"Duplicate case concept_names found: {duplicates}")
        
        # Also validate instance uniqueness across all cases
        all_instances = []
        for hcase in hcases:
            all_instances.extend(hcase.hinstances)
        
        instance_ids = [hinst.concept_instance for hinst in all_instances 
                       if hinst.concept_instance]
        if len(instance_ids) != len(set(instance_ids)):
            duplicates = [id for id in set(instance_ids) if instance_ids.count(id) > 1]
            raise ValidationError(f"Duplicate instance concept_instances found: {duplicates}")
    
    @property
    def hcases(self) -> List[HierarchicalCase]:
        """Get all hierarchical cases in the log."""
        return list(self._hcase_map.values())
    
    @property
    def hcase_map(self) -> Dict[str, HierarchicalCase]:
        """Get mapping from case concept names to cases (defensive copy)."""
        return self._hcase_map.copy()
    
    @property
    def all_instances(self) -> List[HierarchicalInstance]:
        """Get all instances from all cases."""
        instances = []
        for hcase in self._hcase_map.values():
            instances.extend(hcase.hinstances)
        return instances
    
    @property
    def instance_count(self) -> int:
        """Get total number of instances across all cases."""
        return sum(len(hcase.hinstances) for hcase in self._hcase_map.values())
    
    @property
    def case_count(self) -> int:
        """Get number of cases in the log."""
        return len(self._hcase_map)
    
    def get_case(self, concept_name: str) -> Optional[HierarchicalCase]:
        """Get a case by concept name."""
        return self._hcase_map.get(concept_name)
    
    def get_instance(self, concept_instance: str) -> Optional[HierarchicalInstance]:
        """Get an instance by concept_instance across all cases."""
        for hcase in self._hcase_map.values():
            for hinst in hcase.hinstances:
                if hinst.concept_instance == concept_instance:
                    return hinst
        return None
    
    def get_cases_by_level(self, level: int) -> List[HierarchicalCase]:
        """Get all cases at a specific hierarchy level."""
        return [hcase for hcase in self._hcase_map.values() 
                if hcase.hierarchy_level == level]
    
    def get_instances_by_concept_name(self, concept_name: str) -> List[HierarchicalInstance]:
        """Get all instances with a specific concept name."""
        instances = []
        for hcase in self._hcase_map.values():
            for hinst in hcase.hinstances:
                if hinst.concept_name == concept_name:
                    instances.append(hinst)
        return instances
    
    def filter_cases(self, predicate) -> List[HierarchicalCase]:
        """Filter cases based on a predicate function."""
        return [hcase for hcase in self._hcase_map.values() if predicate(hcase)]
    
    def filter_instances(self, predicate) -> List[HierarchicalInstance]:
        """Filter instances across all cases based on a predicate function."""
        instances = []
        for hcase in self._hcase_map.values():
            for hinst in hcase.hinstances:
                if predicate(hinst):
                    instances.append(hinst)
        return instances
    
    def contains_case(self, concept_name: str) -> bool:
        """Check if log contains a case with given concept name."""
        return concept_name in self._hcase_map
    
    def contains_instance(self, concept_instance: str) -> bool:
        """Check if log contains an instance with given concept_instance."""
        return self.get_instance(concept_instance) is not None
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get summary statistics about the log."""
        stats = {
            "case_count": self.case_count,
            "instance_count": self.instance_count,
            "hierarchy_level": self.hierarchy_level,
            "avg_instances_per_case": self.instance_count / max(self.case_count, 1)
        }
        
        if self.hcases:
            instance_counts = [len(hcase.hinstances) for hcase in self.hcases]
            stats.update({
                "min_instances_per_case": min(instance_counts),
                "max_instances_per_case": max(instance_counts),
            })
        
        return stats
    
    def __iter__(self) -> Iterator[HierarchicalCase]:
        """Iterate over cases in the log."""
        return iter(self._hcase_map.values())
    
    def __len__(self) -> int:
        """Number of cases in the log."""
        return len(self._hcase_map)
    
    def __contains__(self, item) -> bool:
        """Check if case concept name or case object is in the log."""
        if isinstance(item, str):
            return item in self._hcase_map
        elif isinstance(item, HierarchicalCase):
            return item in self._hcase_map.values()
        return False
    
    def __getitem__(self, concept_name: str) -> HierarchicalCase:
        """Get case by concept name (raises KeyError if not found)."""
        if concept_name not in self._hcase_map:
            raise KeyError(f"Case '{concept_name}' not found in log")
        return self._hcase_map[concept_name]
    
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

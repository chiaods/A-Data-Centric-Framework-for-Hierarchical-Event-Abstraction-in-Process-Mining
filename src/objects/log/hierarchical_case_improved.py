"""
Hierarchical case implementation representing a partial order of instances.
"""

from __future__ import annotations
from typing import Optional, List, Dict, Tuple, Iterator
import networkx as nx
import itertools
from .hierarchical_instance import HierarchicalInstance
from .util import ImmutableMixin, AttributeNormalizer, Validator, ValidationError
from copy import deepcopy


class HierarchicalCaseFactory:
    """Factory for creating HierarchicalCase objects."""
    
    @staticmethod
    def from_instances(hinstances: List[HierarchicalInstance],
                      relations: Optional[List[Tuple[HierarchicalInstance, HierarchicalInstance]]] = None,
                      concept_name: Optional[str] = None,
                      hierarchy_level: Optional[int] = None,
                      **kwargs) -> 'HierarchicalCase':
        """Create a HierarchicalCase from instances."""
        if not hinstances:
            raise ValidationError("Cannot create case from empty instance list")
        
        Validator.validate_hinstances_consistency(hinstances)
        kwargs = AttributeNormalizer.normalize_kwargs(kwargs)
        
        case = HierarchicalCase.__new__(HierarchicalCase)
        case._init_base()
        case._init_from_instances(hinstances, relations, concept_name, hierarchy_level, kwargs)
        case._freeze()
        return case
    
    @staticmethod
    def from_relations(relations: List[Tuple[HierarchicalInstance, HierarchicalInstance]],
                      concept_name: Optional[str] = None,
                      hierarchy_level: Optional[int] = None,
                      **kwargs) -> 'HierarchicalCase':
        """Create a HierarchicalCase from relations (instances inferred)."""
        if not relations:
            raise ValidationError("Cannot create case from empty relations list")
        
        # Extract unique instances from relations
        hinstances = list({inst for relation in relations for inst in relation})
        return HierarchicalCaseFactory.from_instances(
            hinstances, relations, concept_name, hierarchy_level, **kwargs
        )


class HierarchicalCase(nx.DiGraph, ImmutableMixin):
    """
    Represents a case as a partial order of hierarchical instances.
    
    Inherits from nx.DiGraph where:
    - Nodes are HierarchicalInstance objects
    - Edges represent precedence relationships
    - Node attributes include the instance object itself
    """
    
    def __init__(self, hinstances: Optional[List[HierarchicalInstance]] = None, **kwargs):
        """
        Deprecated direct constructor. Use HierarchicalCaseFactory instead.
        
        Kept for backward compatibility.
        """
        nx.DiGraph.__init__(self)
        ImmutableMixin.__init__(self)
        
        self._init_base()
        
        if hinstances:
            relations = kwargs.pop('relations', None)
            concept_name = kwargs.pop('concept_name', None)
            hierarchy_level = kwargs.pop('hierarchy_level', None)
            kwargs = AttributeNormalizer.normalize_kwargs(kwargs)
            
            self._init_from_instances(hinstances, relations, concept_name, hierarchy_level, kwargs)
        
        self._freeze()
    
    def _init_base(self):
        """Initialize base attributes."""
        self.concept_name: Optional[str] = None
        self.hierarchy_level: Optional[int] = None
    
    def _init_from_instances(self, hinstances: List[HierarchicalInstance],
                           relations: Optional[List[Tuple[HierarchicalInstance, HierarchicalInstance]]],
                           concept_name: Optional[str],
                           hierarchy_level: Optional[int],
                           extra_attrs: Dict[str, Any]):
        """Initialize from instances and optional relations."""
        # Synchronize attributes with instances
        self._synchronize_attributes(hinstances, concept_name, hierarchy_level)
        
        # Add instances as nodes
        for hinstance in hinstances:
            self._add_instance(hinstance)
        
        # Add relations
        self._add_relations(relations)
        
        # Set extra attributes
        for name, value in extra_attrs.items():
            self._set_extra_attr(name, value)
    
    def _synchronize_attributes(self, hinstances: List[HierarchicalInstance],
                               concept_name: Optional[str],
                               hierarchy_level: Optional[int]):
        """Synchronize case attributes with instances."""
        first_instance = hinstances[0]
        
        # Determine concept_name
        if concept_name:
            self._make_immutable('concept_name', concept_name)
            # Validate consistency
            if first_instance.case_concept_name and first_instance.case_concept_name != concept_name:
                raise ValidationError(
                    f"Provided concept_name '{concept_name}' conflicts with "
                    f"instance case_concept_name '{first_instance.case_concept_name}'"
                )
        elif first_instance.case_concept_name:
            self._make_immutable('concept_name', first_instance.case_concept_name)
        else:
            raise ValidationError("concept_name must be provided or available from instances")
        
        # Determine hierarchy_level
        if hierarchy_level is not None:
            self._make_immutable('hierarchy_level', hierarchy_level)
            # Validate consistency
            if (first_instance.hierarchy_level is not None and 
                first_instance.hierarchy_level != hierarchy_level):
                raise ValidationError(
                    f"Provided hierarchy_level {hierarchy_level} conflicts with "
                    f"instance hierarchy_level {first_instance.hierarchy_level}"
                )
        elif first_instance.hierarchy_level is not None:
            self._make_immutable('hierarchy_level', first_instance.hierarchy_level)
        else:
            raise ValidationError("hierarchy_level must be provided or available from instances")
    
    def _add_instance(self, hinstance: HierarchicalInstance):
        """Add an instance as a node."""
        self.add_node(hinstance, obj=hinstance)
    
    def _add_relations(self, relations: Optional[List[Tuple[HierarchicalInstance, HierarchicalInstance]]]):
        """Add relations based on hierarchy level."""
        if self.hierarchy_level == 0:
            if relations:
                raise ValidationError(
                    "Relations for level 0 are automatically inferred from timestamps "
                    "and cannot be manually specified"
                )
            self._infer_temporal_relations()
        elif relations:
            self._add_manual_relations(relations)
    
    def _infer_temporal_relations(self):
        """Infer relations from temporal ordering for level 0 cases."""
        instances = list(self.nodes())
        
        for inst1, inst2 in itertools.combinations(instances, 2):
            if (inst1.time_complete and inst2.time_start and 
                inst1.time_complete <= inst2.time_start):
                self.add_edge(inst1, inst2)
            elif (inst2.time_complete and inst1.time_start and 
                  inst2.time_complete <= inst1.time_start):
                self.add_edge(inst2, inst1)
    
    def _add_manual_relations(self, relations: List[Tuple[HierarchicalInstance, HierarchicalInstance]]):
        """Add manually specified relations."""
        for src, tgt in relations:
            if src not in self.nodes() or tgt not in self.nodes():
                raise ValidationError(
                    f"Relation ({src.concept_instance} -> {tgt.concept_instance}) "
                    "references instances not in this case"
                )
            self.add_edge(src, tgt)
    
    @property
    def hinstances(self) -> List[HierarchicalInstance]:
        """Get all hierarchical instances in this case."""
        return [data['obj'] for _, data in self.nodes(data=True)]
    
    @property
    def hinstance_map(self) -> Dict[str, HierarchicalInstance]:
        """Get mapping from instance IDs to instances."""
        return {inst.concept_instance: data['obj'] 
                for inst, data in self.nodes(data=True)
                if inst.concept_instance}
    
    @property
    def relations(self) -> List[Tuple[str, str]]:
        """Get all relations as (source_id, target_id) tuples."""
        return [(src.concept_instance, tgt.concept_instance) 
                for src, tgt in self.edges()
                if src.concept_instance and tgt.concept_instance]
    
    @property
    def start_instances(self) -> List[HierarchicalInstance]:
        """Get instances with no predecessors."""
        return [node for node in self.nodes() if self.in_degree(node) == 0]
    
    @property
    def end_instances(self) -> List[HierarchicalInstance]:
        """Get instances with no successors."""
        return [node for node in self.nodes() if self.out_degree(node) == 0]
    
    def get_predecessors(self, instance: HierarchicalInstance) -> List[HierarchicalInstance]:
        """Get all predecessors of an instance."""
        return list(self.predecessors(instance))
    
    def get_successors(self, instance: HierarchicalInstance) -> List[HierarchicalInstance]:
        """Get all successors of an instance."""
        return list(self.successors(instance))
    
    def is_reachable(self, source: HierarchicalInstance, target: HierarchicalInstance) -> bool:
        """Check if target is reachable from source."""
        return nx.has_path(self, source, target)
    
    def get_topological_order(self) -> List[HierarchicalInstance]:
        """Get instances in topological order."""
        try:
            return list(nx.topological_sort(self))
        except nx.NetworkXError as e:
            raise ValidationError(f"Case contains cycles: {e}")
    
    def validate_acyclic(self) -> bool:
        """Validate that the case is acyclic."""
        return nx.is_directed_acyclic_graph(self)
    
    def to_reduced_graph(self) -> 'HierarchicalCase':
        """Return transitive reduction of this case."""
        reduced_nx = nx.transitive_reduction(self)
        
        # Create new HierarchicalCase with reduced relations
        reduced_case = HierarchicalCase.__new__(HierarchicalCase)
        reduced_case._init_base()
        
        # Copy attributes
        reduced_case._make_immutable('concept_name', self.concept_name)
        reduced_case._make_immutable('hierarchy_level', self.hierarchy_level)
        reduced_case._extra_attributes = self._extra_attributes.copy()
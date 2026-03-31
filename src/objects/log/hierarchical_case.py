from typing import Optional, List, Dict, Tuple
import networkx as nx
import itertools
from src.objects.log.hierarchical_instance import HierarchicalInstance
from src.objects.log.util.validate import validate_elements_consistency
from src.objects.log.util.util import synchronize_attribute
from copy import deepcopy
from typing import Any, Iterator


# ToDo: Transitive reduction

# ToDo: set level and case-id after initatilzaiton need to try to proporate


class HierarchicalCaseFactory:
    """Factory for creating HierarchicalCase objects."""

    @staticmethod
    def from_hinstances(hinstances: List[HierarchicalInstance],
                        relations: Optional[List[Tuple[HierarchicalInstance, HierarchicalInstance]]] = None,
                        concept_name: Optional[str] = None,
                        # hierarchy_level: Optional[int] = None,
                        **kwargs) -> 'HierarchicalCase':
        """Create a HierarchicalCase from instances."""
        if not hinstances:
            raise ValueError("Cannot create hierarchical case from empty instance list")

        validate_elements_consistency(hinstances, ['hierarchy_level', 'case_concept_name'])

        return HierarchicalCase(
            hinstances=hinstances,
            relations=relations,
            concept_name=concept_name,
            # hierarchy_level=hierarchy_level,
            **kwargs
        )

    @staticmethod
    def from_relations(relations: List[Tuple[HierarchicalInstance, HierarchicalInstance]],
                       concept_name: Optional[str] = None,
                       hierarchy_level: Optional[int] = None,
                       **kwargs) -> 'HierarchicalCase':
        """Create a HierarchicalCase from relations (instances inferred)."""
        if not relations:
            raise ValueError("Cannot create hierarchical case from empty relations list")

        # Extract unique instances from relations
        hinstances = list({hinst for relation in relations for hinst in relation})
        return HierarchicalCaseFactory.from_hinstances(
            hinstances, relations, concept_name, hierarchy_level, **kwargs
        )


class HierarchicalCase(nx.DiGraph):
    """
    Represents a case, which is a partial order of instances.
    Nodes of the graph are Instance IDs, with the full Instance object stored as a node attribute.
    """

    _ATTR_NAME_MAPPING = {
        'concept:name': 'concept_name',
        'hierarchy:level': 'hierarchy_level'
    }

    def __init__(self,
                 hinstances: Optional[List[HierarchicalInstance]] = None,
                 relations: Optional[List[Tuple[HierarchicalInstance, HierarchicalInstance]]] = None,
                 concept_name: Optional[str] = None,
                 hierarchy_level: Optional[int] = None,
                 **kwargs):

        super().__init__()

        self.concept_name = concept_name
        self.hierarchy_level = hierarchy_level

        self._hinstance_map: Dict[str, HierarchicalInstance] = {}
        self._extra_attributes: Dict[str, Any] = kwargs

        if hinstances:
            self._init_from_hinstances(hinstances, relations, concept_name, hierarchy_level)

    def _init_from_hinstances(self, hinstances: List[HierarchicalInstance],
                             relations: Optional[List[Tuple[HierarchicalInstance, HierarchicalInstance]]],
                             concept_name: Optional[str], hierarchy_level: Optional[int]):
        validate_elements_consistency(hinstances, ['hierarchy_level', 'case_concept_name'])
        synchronize_attribute(self, hinstances, 'concept_name', 'case_concept_name', concept_name)
        synchronize_attribute(self, hinstances, 'hierarchy_level', 'hierarchy_level', None)

        for hinstance in hinstances:
            self.add_hinstance(hinstance)

        self.define_relations(relations)

    def _infer_temporal_relations(self) -> None:
        instances = list(self.nodes())
        for hinst1, hinst2 in itertools.combinations(instances, 2):
            if hinst1.time_complete <= hinst2.time_start and \
                    hinst1.time_start < hinst2.time_complete:
                self.add_edge(hinst1, hinst2)
            elif hinst2.time_complete < hinst1.time_start and \
                    hinst2.time_start < hinst1.time_complete:
                self.add_edge(hinst2, hinst1)

    def _add_manual_relations(self, relations: List[Tuple[HierarchicalInstance, HierarchicalInstance]]):
        """Add manually specified relations."""
        for src, tgt in relations:
            if src not in self.nodes() or tgt not in self.nodes():
                raise ValueError(
                    f"Relation ({src.concept_instance} -> {tgt.concept_instance}) "
                    "references instances not in this case"
                )
            self.add_edge(src, tgt)


    # def add_relation_with_attr(self, relation: Tuple[HierarchicalInstance, HierarchicalInstance],
    #                            attr_key: str, attr_val: Any):
    #     """Add manually specified relations."""
    #     src, tgt = relation
    #     if src not in self.nodes() or tgt not in self.nodes():
    #         raise ValueError(
    #             f"Relation ({src.concept_instance} -> {tgt.concept_instance}) "
    #             "references instances not in this case"
    #         )
    #     self.add_edge(src, tgt, {attr_key: attr_val})

    def define_relations(self, relations: Optional[List[Tuple[HierarchicalInstance, HierarchicalInstance]]] = None) -> None:
        """Add relations based on hierarchy level."""
        if self.hierarchy_level == 0:
            if relations:
                raise ValueError(
                    "Relations for level 0 are automatically inferred from timestamps "
                    "and cannot be manually specified"
                )
            self._infer_temporal_relations()
        elif relations:
            self._add_manual_relations(relations)

    def add_hinstance(self, hinstance: HierarchicalInstance) -> None:
        if hinstance.concept_instance in self._hinstance_map:
            raise ValueError(
                f"Warning: Instance '{hinstance.concept_instance}' already exists in Case '{self.concept_name}'.")
        self.add_node(hinstance, obj=hinstance)
        self._hinstance_map[hinstance.concept_instance] = hinstance

    @property
    def hinstances(self) -> List[HierarchicalInstance]:
        return list(self.__iter__())

    @property
    def hinstance_map(self) -> Dict[str, HierarchicalInstance]:
        return self._hinstance_map

    @property
    def relations(self) -> List[Tuple[HierarchicalInstance, HierarchicalInstance]]:
        return [edge for edge in self.edges()]

    def to_plain_graph(self) -> nx.DiGraph:
        return nx.DiGraph(self)

    def reverse_as_digraph(self) -> nx.DiGraph:
        g = nx.DiGraph()
        g.add_nodes_from(self.nodes(data=True))
        g.add_edges_from((v, u, deepcopy(attrs)) for u, v, attrs in self.edges(data=True))
        g.graph.update(deepcopy(self.graph))
        return g

    def __iter__(self) -> Iterator[HierarchicalInstance]:
        return iter(self._hinstance_map.values())

    def __len__(self) -> int:
        return len(self._hinstance_map)


    # ToDo: the input type needs to be changed
    def __getitem__(self, hinst_id: str) -> HierarchicalInstance:
        if hinst_id in self._hinstance_map:
            return self._hinstance_map[hinst_id]
        return super().__getitem__(hinst_id)  # fallback to DiGraph adjacency for edge

    #     try:
    #         return self._hinstance_map[hinst_id]
    #     except:
    #         print('HERE')
    #         print(hinst_id)
    #         print(self._hinstance_map)
    #         return self._hinstance_map[hinst_id]

    def __contains__(self, hinstance: HierarchicalInstance) -> bool:
        return hinstance in self.hinstances





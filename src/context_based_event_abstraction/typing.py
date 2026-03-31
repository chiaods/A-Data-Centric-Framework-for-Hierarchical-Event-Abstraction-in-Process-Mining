from typing import Tuple, List, Set, Union, Dict
from src.objects.log.hierarchical_instance import HierarchicalInstance
from typing import TypeAlias, FrozenSet, Optional
import numpy as np
import numpy.typing as npt
from bidict import bidict
from multiset import Multiset
import networkx as nx

HierarchicalAct: TypeAlias = str
DirectedSurroundingInstances: TypeAlias = List[HierarchicalInstance]
SurroundingInstances: TypeAlias = Tuple[DirectedSurroundingInstances, DirectedSurroundingInstances]
NeighboringInstances: TypeAlias = Dict[HierarchicalInstance, SurroundingInstances]

StructuralRepresentations: TypeAlias = Union[Set, Multiset, nx.DiGraph]
#ToDo:
ActivityContextElem: TypeAlias = Tuple[StructuralRepresentations, int]  # (structure, frequency)
AggregatedActivityContext: TypeAlias = List[ActivityContextElem]
ActivityContext: TypeAlias = Dict[HierarchicalAct, Tuple[AggregatedActivityContext, AggregatedActivityContext]]
InstanceContext: TypeAlias = Dict[HierarchicalInstance, Tuple[StructuralRepresentations, StructuralRepresentations]]
Context: TypeAlias = Union[ActivityContext, InstanceContext]






# DistanceMatrix and MembershipMatrix are 2D arrays of floats
DistanceMatrix: TypeAlias = npt.NDArray[np.float64] # 2D arrays of floats
MembershipMatrix: TypeAlias = npt.NDArray[np.float64] # 2D arrays of floats
Memberships: TypeAlias = Dict[Union[HierarchicalInstance, HierarchicalAct], List[Tuple[str, Set[HierarchicalAct], float]]] # a dict of memberships per element; memberships is a list of probability of each cluster, represented by a tuple of abstraction_class name, abstraction_class, and the probabilty
# ElemIdxMapping: TypeAlias = bidict[Union[str, HierarchicalInstance], int] # a bidirectional dict mapping string keys to ints
AbstractedClasses: TypeAlias = List[Optional[Set[HierarchicalAct]]]
AbstractedClassNames: TypeAlias = List[Optional[str]]
Name2AbstractionClassesMapping: TypeAlias = bidict[str, FrozenSet[HierarchicalAct]]




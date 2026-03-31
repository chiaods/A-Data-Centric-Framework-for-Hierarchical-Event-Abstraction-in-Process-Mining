from typing import Union
from bidict import bidict
from src.objects.log.hierarchical_instance import HierarchicalInstance
import networkx as nx
from networkx.algorithms import isomorphism
from typing import List, Set
from multiset import Multiset
from src.core.config import ContextBasedConfig
import hashlib
from src.context_based_event_abstraction.typing import DistanceMatrix
from pm4py.objects.log.obj import Event
import numpy as np

def index_elements(elements: Union[List[str], List[HierarchicalInstance]]):
    if all(isinstance(elem, HierarchicalInstance) for elem in elements):
        sorted_elements = sorted(elements, key=lambda inst: int(inst.concept_instance))
    elif all(isinstance(elem, Event) for elem in elements):
        sorted_elements = sorted(elements, key=lambda inst: int(inst['concept:instance']))
    elif all(isinstance(elem, str) and elem.isdigit() for elem in elements):
        sorted_elements = sorted(elements, key=lambda id_str: int(id_str))
    elif all(isinstance(elem, str) for elem in elements):
        sorted_elements = sorted(elements)
    else:
        raise ValueError("All elements must be of the same type: either all strings or all HierarchicalInstances.")

    return bidict({element: idx for idx, element in enumerate(sorted_elements)})


def is_isomorphic(g1: nx.DiGraph, g2: nx.DiGraph, label_attr: str) -> bool:
    # nm = isomorphism.categorical_node_match(label_attr, None)
    # return nx.is_isomorphic(g1, g2, node_match=nm)

    # Quick size check
    if len(g1.nodes) != len(g2.nodes) or len(g1.edges) != len(g2.edges):
        return False

    # Quick label distribution check
    g1_labels = sorted(data.get(label_attr, None) for _, data in g1.nodes(data=True))
    g2_labels = sorted(data.get(label_attr, None) for _, data in g2.nodes(data=True))
    if g1_labels != g2_labels:
        return False

    # Compare canonical hashes
    hash1 = graph_to_canonical_hash(g1, label_attr)
    hash2 = graph_to_canonical_hash(g2, label_attr)

    return hash1 == hash2

def union_struc_repres(struc_repres: Union[List[Set[str]], List[Multiset], List[nx.DiGraph]],
                       struc_typ: ContextBasedConfig.StructuralRepresentation,
                       label_attr: str) -> Union[Set[frozenset], Set[nx.DiGraph]]:
    if struc_typ == ContextBasedConfig.StructuralRepresentation.SET:
        return _union_sets(struc_repres)
    elif struc_typ == ContextBasedConfig.StructuralRepresentation.MULTISET:
        return _union_multisets(struc_repres)
    elif struc_typ == ContextBasedConfig.StructuralRepresentation.GRAPH:
        graph_struc_repres = []
        for struc_repre in struc_repres:
            if isinstance(struc_repre, dict):
                graph_struc_repres.append(_reconstruct_as_graph(struc_repre))
            else:
                graph_struc_repres.append(struc_repre)
        return _union_graphs(graph_struc_repres, label_attr)


def _reconstruct_as_graph(graph_dicto):
    graph = nx.DiGraph()
    for node, label in zip(graph_dicto['nodes'], graph_dicto['labels']):
        graph.add_node(node, label=label)

    graph.add_edges_from(graph_dicto['edges'])
    return graph


def graph_to_canonical_hash(graph: nx.DiGraph, label_attr: str) -> str:
    """Convert graph to unique canonical hash - O(1) comparisons"""
    # Create canonical representation that captures structure and labels
    canonical_data = []

    # Nodes: sort by (label, degree) for consistent ordering
    nodes_sorted = sorted(graph.nodes(),
                          key=lambda n: (graph.nodes[n].get(label_attr, ''), graph.degree(n)))
    for node in nodes_sorted:
        label = graph.nodes[node].get(label_attr, '')
        canonical_data.append(f"node:{label}:{graph.degree(node)}")

    # Edges: sort by (source_label, target_label)
    edges_sorted = sorted(graph.edges(),
                          key=lambda e: (graph.nodes[e[0]].get(label_attr, ''),
                                         graph.nodes[e[1]].get(label_attr, '')))
    for u, v in edges_sorted:
        u_label = graph.nodes[u].get(label_attr, '')
        v_label = graph.nodes[v].get(label_attr, '')
        canonical_data.append(f"edge:{u_label}->{v_label}")

    # Create unique hash
    return hashlib.md5('|'.join(canonical_data).encode()).hexdigest()


def _union_graphs(graphs: List[nx.DiGraph], label_attr: str) -> Set[nx.DiGraph]:
    seen_hashes = set()
    unique_graphs = set()

    for graph in graphs:
        graph_hash = graph_to_canonical_hash(graph, label_attr)
        if graph_hash not in seen_hashes:
            seen_hashes.add(graph_hash)
            unique_graphs.add(graph)

    return unique_graphs

def _union_sets(sets: List[Set[str]]): return {frozenset(s) for s in sets}


def _union_multisets(multisets: List[Multiset]): return {frozenset(ms.items()) for ms in multisets}


def transform_distance(distance_matrix: DistanceMatrix, elem2idx_mapping: bidict) -> dict:
    n = distance_matrix.shape[0]
    distance = {}
    elems = [elem2idx_mapping.inverse[i] for i in range(n)]
    rows, cols = np.triu_indices(n)
    for r, c in zip(rows, cols):
        dist = distance_matrix[r, c]
        elem1, elem2 = elems[r], elems[c]
        distance[(elem1, elem2)] = distance[(elem2, elem1)] = dist # symmetric
    return distance


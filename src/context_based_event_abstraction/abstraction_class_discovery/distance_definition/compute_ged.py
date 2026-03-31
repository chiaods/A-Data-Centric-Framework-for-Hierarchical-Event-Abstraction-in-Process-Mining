from concurrent.futures import ThreadPoolExecutor, TimeoutError
import torch
import numpy as np
from scipy.optimize import linear_sum_assignment
import networkx as nx


def _instance_match(node1, node2):
    label1 = node1.get('label', '')
    label2 = node2.get('label', '')
    return label1.lower() == label2.lower()


def _compute_exact(context1: nx.DiGraph, context2: nx.DiGraph, timeout: int = 3) -> float:
    def _ged():
        return nx.graph_edit_distance(context1, context2, node_match=_instance_match)
    # Use ThreadPoolExecutor for real timeout
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(_ged)
        try:
            ged = future.result(timeout=timeout)
            if ged is None or ged == float('inf'):
                raise TimeoutError("GED returned None or infinity")
            return ged
        except TimeoutError:
            future.cancel()
            # ged = _fast_approximate_ged(context1, context2, _instance_match)
            # print(f"Using approximate GED: {ged}")
            return None

        except Exception as e:
            # ged = _fast_approximate_ged(context1, context2, _instance_match)
            return None


# def _approximate_ged(context1: nx.DiGraph, context2: nx.DiGraph) -> float:
#     """Compute fast approximate GED."""
#     return _fast_approximate_ged(context1, context2, _instance_match)


def apply(context1: nx.DiGraph, context2: nx.DiGraph) -> float:

    if len(context1.nodes) == 0 or len(context2.nodes) == 0:
        ged = _get_maximum_possible_ged(context1, context2)
        normalized_factor = len(context1.nodes) + len(context1.edges) + len(context2.nodes) + len(context2.edges)
        return ged / normalized_factor if normalized_factor > 0 else ged

    use_exact = len(context1.nodes) <= 5 and len(context2.nodes) <= 5

    if use_exact:
        ged = _compute_exact(context1, context2, timeout=10)
        if ged is None:
            # Timeout or failure → fallback
            ged = _approximate_ged(context1, context2)
            # print(f"Using approximate GED: {ged}")
    else:
        ged = _approximate_ged(context1, context2)

    # Handle infinity case
    if ged == float('inf'):
        # print("GED is infinity, using maximum possible distance...")
        ged = _get_maximum_possible_ged(context1, context2)

    normalized_factor = len(context1.nodes) + len(context1.edges) + len(context2.nodes) + len(context2.edges)
    return ged / normalized_factor if normalized_factor > 0 else ged


# def _fast_approximate_ged(graph1, graph2, node_match, max_iterations=50):
#     """Fast approximation with limited iterations"""
#     try:
#         ged_gen = nx.optimize_graph_edit_distance(graph1, graph2, node_match=node_match)
#         best_ged = float('inf')
#         for i, current_ged in enumerate(ged_gen):
#             if current_ged < best_ged and current_ged != float('inf'):
#                 best_ged = current_ged
#             if i >= max_iterations and best_ged != float('inf'):
#                 break
#
#         # If we still have infinity, use fallback
#         if best_ged == float('inf'):
#             return _simple_ged_estimate(graph1, graph2)
#
#         return best_ged
#     except:
#         return _simple_ged_estimate(graph1, graph2)


# ------------------------------
# Node Embeddings
# ------------------------------
def graph_to_node_embeddings(graph: nx.DiGraph, label_to_idx=None):
    """
    Convert nx.DiGraph to node embeddings.
    Embedding = one-hot node label + node degree
    """
    labels = [data.get('label', '') for _, data in graph.nodes(data=True)]
    if label_to_idx is None:
        unique_labels = sorted(list(set(labels)))
        label_to_idx = {label: i for i, label in enumerate(unique_labels)}

    embeddings = []
    for node in graph.nodes():
        label_vec = np.zeros(len(label_to_idx))
        label = graph.nodes[node].get('label', '')
        if label in label_to_idx:
            label_vec[label_to_idx[label]] = 1
        degree = graph.degree[node]
        embedding = np.concatenate([label_vec, [degree]])
        embeddings.append(embedding)

    return torch.tensor(embeddings, dtype=torch.float), label_to_idx


# ------------------------------
# Approximate GED for a pair
# ------------------------------
def _approximate_ged(graph_a: nx.DiGraph, graph_b: nx.DiGraph, device='cpu'):
    # Step 1: Node embeddings
    emb_a, label_to_idx = graph_to_node_embeddings(graph_a)
    emb_b, _ = graph_to_node_embeddings(graph_b, label_to_idx=label_to_idx)

    # Move to GPU if available
    emb_a = emb_a.to(device)
    emb_b = emb_b.to(device)

    if len(emb_a) == 0 or len(emb_b) == 0:
        # Handle empty graphs
        max_edits = len(graph_a.nodes()) + len(graph_a.edges()) + len(graph_b.nodes()) + len(graph_b.edges())
        return float(max_edits)

    # Step 2: Node-to-node distances
    dist_matrix = torch.cdist(emb_a, emb_b)  # Euclidean distance

    # Step 3: Approximate GED via Hungarian matching
    dist_matrix_np = dist_matrix.cpu().numpy()
    row_ind, col_ind = linear_sum_assignment(dist_matrix_np)
    ged = dist_matrix_np[row_ind, col_ind].sum()

    # Normalize by max nodes to get size-independent distance
    return ged / max(len(graph_a.nodes()), len(graph_b.nodes()))


def _get_maximum_possible_ged(graph1, graph2):
    """Calculate the maximum possible GED when graphs are completely different"""
    # Maximum GED would be: delete all nodes from graph1 + insert all nodes to graph2
    max_node_edits = len(graph1.nodes()) + len(graph2.nodes())

    # Plus: delete all edges from graph1 + insert all edges to graph2
    max_edge_edits = len(graph1.edges()) + len(graph2.edges())

    return max_node_edits + max_edge_edits


def _simple_ged_estimate(graph1, graph2):
    """Simple fallback GED estimation that never returns infinity"""
    node_diff = abs(len(graph1.nodes()) - len(graph2.nodes()))
    edge_diff = abs(len(graph1.edges()) - len(graph2.edges()))

    labels1 = {data.get('label', '').lower() for _, data in graph1.nodes(data=True)}
    labels2 = {data.get('label', '').lower() for _, data in graph2.nodes(data=True)}
    common_labels = len(labels1.intersection(labels2))
    label_mismatch = (len(labels1) + len(labels2) - 2 * common_labels)

    total_ged = node_diff + edge_diff + label_mismatch

    # Ensure we never return infinity
    return min(total_ged, _get_maximum_possible_ged(graph1, graph2))




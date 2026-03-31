import numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import List
import multiprocessing as mp
from . import compute_ged
from tqdm import tqdm
from src.context_based_event_abstraction.typing import StructuralRepresentations
from . import instance_distance
from src.core.config import ContextBasedConfig


def apply(contexts: List[StructuralRepresentations]) -> List[List[float]]:
    config = ContextBasedConfig.instance()

    n = len(contexts)
    D = np.zeros((n, n), dtype=float)

    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]

    if config.struc_repre == ContextBasedConfig.StructuralRepresentation.SET or \
            config.struc_repre == ContextBasedConfig.StructuralRepresentation.MULTISET:
        for i, j in pairs:
            result = instance_distance.apply(contexts[i], contexts[j])
            D[i][j] = D[j][i] = result
    else:
        total_pairs = len(pairs)
        completed = 0
        num_workers = 2 #max(1, mp.cpu_count() - 3)

        with ProcessPoolExecutor(max_workers=num_workers) as executor:
            # Submit all tasks
            future_to_pair = {
                executor.submit(compute_ged.apply, contexts[i], contexts[j]): (i, j)
                for i, j in pairs
            }

            for future in tqdm(as_completed(future_to_pair), total=len(future_to_pair), desc="GED pairs"):
                i, j = future_to_pair[future]
                try:
                    result = future.result()
                    D[i][j] = D[j][i] = result
                except Exception as e:
                    raise ValueError(f"Error computing ({i},{j}): {e}")
                    # D[i][j] = D[j][i] = float('inf')
                completed += 1
                print(f"Progress: {completed}/{total_pairs} pairs completed", end='\r')

    return D






#
#
# import torch
# import numpy as np
# from scipy.optimize import linear_sum_assignment
# from typing import List
# import networkx as nx
# from tqdm import tqdm
#
#
# def apply_graph(contexts: List[StructuralRepresentations]) -> List[List[float]]:
#     n = len(contexts)
#     D_matrix = np.zeros((n, n), dtype=float)
#
#     # Compute upper triangle only
#     pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
#
#     for i, j in tqdm(pairs, desc="Computing approximate GED"):
#         D_matrix[i, j] = D_matrix[j, i] = approx_ged(contexts[i], contexts[j], device='cpu')
#
#     np.fill_diagonal(D_matrix, 0)
#     return D_matrix







import numpy as np
from src.core.config import ContextBasedConfig
from typing import Optional
import numpy.typing as npt


def apply(data_matrix: npt.NDArray[np.float64], max_k: Optional[int] = None) -> Optional[int]:
    config = ContextBasedConfig.instance()
    min_k = 2
    if config.clustering_algo == ContextBasedConfig.ClusteringAlgo.KFCM:
        return _optimal_k_kfcm(data_matrix, max_k)
    elif config.clustering_algo == ContextBasedConfig.ClusteringAlgo.SPECTRAL:
        return _optimal_k_spectral(data_matrix, max_k)
    elif config.clustering_algo == ContextBasedConfig.ClusteringAlgo.AGGLOMERATIVE:
        return _optimal_k_agglomerative(data_matrix, max_k)
    elif config.clustering_algo == ContextBasedConfig.ClusteringAlgo.KMEDOIDS:
        return _optimal_k_kmedoids(data_matrix, max_k)
    return None


def _optimal_k_kfcm(data_matrix, max_k=None):
    """
    Optimized auto-selection of k for KFCM clustering.
    Uses subsampling, warm-starting, early stopping, and efficient FPC.
    """
    from src.context_based_event_abstraction.utils.clustering.kfcm import KFCM

    N = len(data_matrix)
    min_k = 2

    # Subsample similarity matrix if too large
    MAX_SAMPLE = 3000
    if N > MAX_SAMPLE:
        idx = np.random.RandomState(seed=42).choice(N, MAX_SAMPLE, replace=False)
        sub_matrix = data_matrix[np.ix_(idx, idx)]
        N_sub = MAX_SAMPLE
    else:
        sub_matrix = data_matrix
        N_sub = N

    # Reasonable k bound based on empirical properties of KFCM

    kmax = min(20, max(min_k, N_sub // 50)) # Typical upper bound: k ≤ 20 or N/50, whichever is smaller
    if max_k is not None: kmax = min(kmax, max_k)
    if kmax < 2: kmax = 2

    best_fpc = -np.inf
    best_k = 2

    # Compute FPC for each k with warm-start and early stopping
    for k in range(2, kmax + 1):
        model = KFCM(n_clusters=k)
        model.fit(sub_matrix)

        # In-place FPC computation
        np.square(model.U_, out=model.U_)
        fpc = model.U_.sum() / N_sub

        if fpc > best_fpc:
            best_fpc = fpc
            best_k = k
        else:
            break  # early stopping

    return best_k


def _optimal_k_spectral(data_matrix, max_k=None):
    """
    Optimized eigen-gap method to determine k for spectral clustering.
    Uses partial eigenvalue computation for large matrices.
    """
    from scipy.sparse import csgraph
    from scipy.sparse.linalg import eigsh

    N = len(data_matrix)
    min_k = 2

    # ---- 1) Determine upper bound for eigen-gap evaluation ----
    auto_k = max(min_k, int(np.log2(N)))
    if max_k is not None:
        auto_k = min(auto_k, max_k)
    if auto_k < 2:
        return 2

    k = auto_k

    # ---- 2) Construct Laplacian (sparse-friendly) ----
    laplacian = csgraph.laplacian(data_matrix, normed=True)

    # # ---- 3) Compute eigenvalues ----
    # if N <= 1000:
    #     # small: full dense
    #     eigvals = np.sort(np.linalg.eigvalsh(laplacian))
    # else:
    #     # large: compute only smallest k+5 eigenvalues
    #     k_eval = min(k + 5, N - 1)
    #     eigvals = eigsh(laplacian, k=k_eval, which='SM', return_eigenvectors=False)
    #     eigvals = np.sort(eigvals)

    eigvals = (np.sort(np.linalg.eigvalsh(laplacian))
               if N <= 1000 else np.sort(eigsh(laplacian, k=min(k + 5, N - 1),
                                               which='SM', return_eigenvectors=False)))

    # ---- 4) Eigen-gap method ----
    eigval_diffs = np.diff(eigvals[:k])
    if len(eigval_diffs) == 0:
        return 1
    return np.argmax(eigval_diffs) + 1


def _optimal_k_agglomerative(data_matrix, max_k=None):
    """
    Auto-select k for agglomerative clustering using eigen-gap of merge heights.
    Uses condensed distance matrix for efficiency and optional subsampling.
    """
    from scipy.cluster.hierarchy import linkage
    from scipy.spatial.distance import squareform

    N = len(data_matrix)
    min_k = 2

    # ---- Optional subsampling for very large N ----
    MAX_SAMPLE = 2000
    if N > MAX_SAMPLE:
        idx = np.random.RandomState(seed=42).choice(N, MAX_SAMPLE, replace=False)
        sub_matrix = data_matrix[np.ix_(idx, idx)]
        N_sub = MAX_SAMPLE
    else:
        sub_matrix = data_matrix
        N_sub = N

    # ---- Determine k ----
    auto_k = max(min_k, int(np.sqrt(N_sub)))
    if max_k is not None:
        auto_k = min(auto_k, max_k)
    if auto_k < 2:
        return 2
    k = auto_k

    # ---- Compute hierarchical clustering ----
    condensed = squareform(sub_matrix, checks=False)
    Z = linkage(condensed, method='average')

    # ---- Eigen-gap like method to pick k ----
    last_merges = Z[-k:, 2]  # heights of last k merges
    gaps = np.diff(last_merges[::-1])
    if len(gaps) == 0:
        return 2
    best_idx = np.argmax(gaps)
    return best_idx + 2


def _optimal_k_kmedoids(data_matrix, max_k=None):
    """
    Auto-select k for KMedoids using silhouette score.
    Subsampling and early stopping included for speed.
    """
    from sklearn.metrics import silhouette_score
    from sklearn_extra.cluster import KMedoids

    N = len(data_matrix)
    min_k = 2

    # ---- 1) Subsample if large ----
    MAX_SAMPLE = 3000
    if N > MAX_SAMPLE:
        idx = np.random.RandomState(seed=42).choice(N, MAX_SAMPLE, replace=False)
        sub_matrix = data_matrix[np.ix_(idx, idx)]
    else:
        sub_matrix = data_matrix

    # ---- 2) Determine reasonable k range ----
    auto_k = max(min_k, N // 10)
    kmax = min(auto_k, 20)
    if max_k is not None:
        kmax = min(kmax, max_k)
    if kmax < 2:
        return 2

    # ---- 3) Iterate with early stopping ----
    best_score = -np.inf
    best_k = 2
    decrease_count = 0

    for k in range(2, kmax + 1):
        try:
            labels = KMedoids(n_clusters=k, metric='precomputed').fit_predict(sub_matrix)
            score = silhouette_score(sub_matrix, labels, metric='precomputed')
        except Exception:
            continue  # skip k if KMedoids fails

        if score > best_score:
            best_score = score
            best_k = k
            decrease_count = 0
        else:
            decrease_count += 1
            if decrease_count >= 2:  # stop if score declines consecutively
                break

    return best_k


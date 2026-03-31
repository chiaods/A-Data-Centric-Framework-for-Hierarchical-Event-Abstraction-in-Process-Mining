from src.context_based_event_abstraction.typing import Context, DistanceMatrix
from src.core.config import ContextBasedConfig, ClassDrivenConfig, InstanceDrivenConfig
import numpy as np
from typing import Tuple, Union, Optional, List
from . import activity_distance, instance_distance
from bidict import bidict
from itertools import islice
from itertools import combinations_with_replacement
from joblib import Parallel, delayed
from tqdm import tqdm
import tempfile
from abc import ABC, abstractmethod


class ContextDistanceComputation(ABC):
    @abstractmethod
    def compute(self, contexts: Context, elem2idx_mapping: bidict) -> tuple[DistanceMatrix, DistanceMatrix]:
        """Compute preceding and succeeding distance matrices."""
        pass


class ClassDrivenDistanceComputation(ContextDistanceComputation):
    def compute(self, contexts: Context, elem2idx_mapping: bidict[Union[int, str], int]) -> \
            tuple[DistanceMatrix, DistanceMatrix]:
        size = len(elem2idx_mapping)
        preceding_matrix = np.zeros((size, size))
        succeeding_matrix = np.zeros((size, size))

        elements = list(contexts.keys())
        for i, elem1 in enumerate(elements):
            prec_cxt1, succ_cxt1 = contexts[elem1]

            for j, elem2 in enumerate(elements[i+1:], i+1):
                prec_cxt2, succ_cxt2 = contexts[elem2]

                prec_dist, prec_norm = activity_distance.apply(prec_cxt1, prec_cxt2)
                succ_dist, succ_norm = activity_distance.apply(succ_cxt1, succ_cxt2)

                preceding_matrix[i, j] = preceding_matrix[j, i] = prec_norm
                succeeding_matrix[i, j] = succeeding_matrix[j, i] = succ_norm

        return preceding_matrix, succeeding_matrix


class InstanceDrivenDistanceComputation(ContextDistanceComputation):

    @staticmethod
    def _create_memmap(name, shape, dtype=np.float32):
        tmpfile = tempfile.NamedTemporaryFile(prefix=name, suffix=".dat", delete=False)
        path = tmpfile.name
        tmpfile.close()  # Close handle before mapping
        return np.memmap(path, dtype=dtype, mode='w+', shape=shape), path


    @staticmethod
    def _init_worker(ctx, mapping):
        InstanceDrivenDistanceComputation._contexts = ctx
        InstanceDrivenDistanceComputation._mapping = mapping
        # precompute index map for faster access
        InstanceDrivenDistanceComputation._idx = {
            e: mapping[e] for e in mapping
        }


    @staticmethod
    def _compute_pair(pair):
        ctx = InstanceDrivenDistanceComputation._contexts
        idxmap = InstanceDrivenDistanceComputation._idx

        elem1, elem2 = pair
        p1, s1 = ctx[elem1]
        p2, s2 = ctx[elem2]

        idx1, idx2 = idxmap[elem1], idxmap[elem2]

        preceding = instance_distance.apply(p1, p2)
        succeeding = instance_distance.apply(s1, s2)

        return idx1, idx2, preceding, succeeding

    def compute(self, contexts: Context, elem2idx_mapping: bidict,
                n_jobs: int = 10, batch_size: int = 10000) -> tuple[DistanceMatrix, DistanceMatrix]:

        elements = list(contexts.keys())
        size = len(elements)

        # ---- Create memmaps (this is critical for performance) ----
        preceding_matrix, _ = self._create_memmap("preceding", (size, size), dtype=np.float32)
        succeeding_matrix, _ = self._create_memmap("succeeding", (size, size), dtype=np.float32)

        # ---- Lazy generation of pairs ----
        pair_iterator = combinations_with_replacement(elements, 2)
        total_pairs = size * (size + 1) // 2


        # batching helper
        def batched(it, n):
            it = iter(it)
            while True:
                batch = list(islice(it, n))
                if not batch:
                    break
                yield batch


        parallel = Parallel(
            n_jobs=n_jobs,
            backend="loky",
            initializer=self._init_worker,
            initargs=(contexts, elem2idx_mapping),
        )

        # ---- Progress bar ----
        with tqdm(total=total_pairs, desc="Computing distance pairs",
                  unit="pair", ncols=100) as bar:

            for batch in batched(pair_iterator, batch_size):
                results = parallel(
                    delayed(self._compute_pair)(pair)
                    for pair in batch
                )

                # Write into memmap (safe in serial section)
                for idx1, idx2, pre, suc in results:
                    preceding_matrix[idx1, idx2] = preceding_matrix[idx2, idx1] = pre
                    succeeding_matrix[idx1, idx2] = succeeding_matrix[idx2, idx1] = suc

                bar.update(len(batch))

        # ---- Ensure data is stored ----
        preceding_matrix.flush()
        succeeding_matrix.flush()

        return preceding_matrix, succeeding_matrix


DISTANCECOMPUTATION_MAP = {
    ClassDrivenConfig: ClassDrivenDistanceComputation(),
    InstanceDrivenConfig: InstanceDrivenDistanceComputation(),
}

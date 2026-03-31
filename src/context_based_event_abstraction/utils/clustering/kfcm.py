import numpy as np


class KFCM:
    """
    Performs Kernel Fuzzy C-Means (KFCM) clustering on a precomputed similarity matrix.

    Attributes:
    -----------
    n_clusters : int
        The number of clusters (C).
    fuzziness : float
        The fuzziness parameter 'm' (m > 1).
    max_iter : int
        Maximum number of iterations for the algorithm to converge.
    error : float
        Tolerance for convergence.
    random_state : int or None
        Seed for the random number generator for initial membership matrix.
    U_ : numpy.ndarray or None
        Final fuzzy partition matrix of shape (n_clusters, n_samples) after fitting.
        U_[j, i] is the membership of sample i in cluster j.
    obj_func_history_ : list
        List of objective function values at each iteration after fitting.
    """

    def __init__(self, n_clusters, fuzziness=2, max_iter=100, error=1e-5, random_state=None):
        """
        Initializes the KFCM clustering algorithm.

        Parameters:
        -----------
        n_clusters : int
            The number of clusters (C).
        fuzziness : float, optional
            The fuzziness parameter 'm' (m > 1). Common choice is 2.
            Higher values lead to fuzzier clusters.
        max_iter : int, optional
            Maximum number of iterations for the algorithm to converge.
        error : float, optional
            Tolerance for convergence. If the Frobenius norm of the difference
            between the new and old membership matrix is less than this value,
            the algorithm stops.
        random_state : int or None, optional
            Seed for the random number generator for initial membership matrix.
        """
        if not isinstance(n_clusters, int) or n_clusters <= 1:
            raise ValueError("n_clusters must be an integer greater than 1.")
        if not isinstance(fuzziness, (int, float)) or fuzziness <= 1:
            raise ValueError("fuzziness (m) must be a number greater than 1.")
        if not isinstance(max_iter, int) or max_iter <= 0:
            raise ValueError("max_iter must be a positive integer.")
        if not isinstance(error, (int, float)) or error <= 0:
            raise ValueError("error must be a positive number.")

        self.n_clusters = n_clusters
        self.fuzziness = fuzziness
        self.max_iter = max_iter
        self.error = error
        self.random_state = random_state
        self.U_ = None  # To store the final membership matrix
        self.obj_func_history_ = []  # To store the objective function history
        self.probability_matrix_ = None

    def fit(self, K_matrix):
        """
        Performs Kernel Fuzzy C-Means (KFCM) clustering on the precomputed similarity matrix.

        Parameters:
        -----------
        K_matrix : numpy.ndarray
            The precomputed similarity (kernel) matrix of shape (n_samples, n_samples).
            Values should be between 0 and 1, where 1 is perfect similarity.
            Must be symmetric and have 1s on the diagonal.

        Returns:
        --------
        self : object
            Returns the instance itself.
        """
        if not isinstance(K_matrix, np.ndarray) or K_matrix.ndim != 2 or K_matrix.shape[0] != K_matrix.shape[1]:
            raise ValueError("K_matrix must be a square numpy array.")
        if not np.allclose(K_matrix, K_matrix.T):
            print("Warning: K_matrix is not perfectly symmetric. KFCM assumes symmetry.")
        if not np.all((K_matrix >= 0) & (K_matrix <= 1)):
            print("Warning: K_matrix values are not all between 0 and 1. Ensure proper normalization.")

        if self.random_state is not None:
            np.random.seed(self.random_state)

        n_samples = K_matrix.shape[0]
        n_clusters = self.n_clusters
        fuzziness = self.fuzziness

        # Initialize the fuzzy partition matrix U randomly
        # U has shape (n_clusters, n_samples)
        # Each column sums to 1 (memberships for a sample across all clusters)
        U = np.random.rand(n_clusters, n_samples)
        U = U / np.sum(U, axis=0, keepdims=True)  # Normalize columns to sum to 1

        self.obj_func_history_ = []

        # Precompute K_ii (diagonal elements of K_matrix) for efficiency
        K_ii = np.diag(K_matrix)

        for iteration in range(self.max_iter):
            U_old = U.copy()

            # Calculate the numerator and denominator for the membership update rule.
            # This involves sums over the kernel matrix.
            # The KFCM objective function is:
            # J = sum_i=1^N sum_j=1^C (u_ij)^m * (K_ii + K_jj - 2 * K_ij)
            # where K_ii is K(x_i, x_i), K_jj is K(c_j, c_j), and K_ij is K(x_i, c_j)
            # In KFCM, cluster centers c_j are implicitly defined as linear combinations of data points.
            # K(x_i, c_j) is calculated as sum_k (u_kj)^m * K(x_i, x_k) / sum_k (u_kj)^m
            # K(c_j, c_j) is calculated as sum_k sum_l (u_kj)^m * (u_lj)^m * K(x_k, x_l) / (sum_k (u_kj)^m)^2

            # Calculate the denominator for the implicit cluster center definition
            # This is sum_k (u_kj)^m for each cluster j
            U_fuzz = U ** fuzziness
            sum_U_fuzz_j = np.sum(U_fuzz, axis=1)  # Shape (n_clusters,)

            # Avoid division by zero for empty clusters
            sum_U_fuzz_j[sum_U_fuzz_j == 0] = 1e-10  # Small epsilon to prevent NaN/Inf

            # Calculate K(x_i, c_j) for all i, j
            # K_xcj[j, i] = sum_k (u_kj)^m * K_ik / sum_U_fuzz_j[j]
            # This is (U_fuzz @ K_matrix) / sum_U_fuzz_j[:, np.newaxis]
            K_xcj = (U_fuzz @ K_matrix) / sum_U_fuzz_j[:, np.newaxis]  # Shape (n_clusters, n_samples)

            # Calculate K(c_j, c_j) for all j
            # K_cjcj[j] = sum_k sum_l (u_kj)^m * (u_lj)^m * K_kl / (sum_U_fuzz_j[j])^2
            K_cjcj = np.sum(U_fuzz @ K_matrix * U_fuzz, axis=1) / (sum_U_fuzz_j ** 2)  # Shape (n_clusters,)

            # Calculate the kernel-induced distance squared in the feature space
            # d_ij_squared = K(x_i, x_i) + K(c_j, c_j) - 2 * K(x_i, c_j)
            # This is a matrix where d_ij_squared[j, i] is the "distance" from sample i to cluster j
            d_ij_squared = K_ii[np.newaxis, :] + K_cjcj[:, np.newaxis] - 2 * K_xcj

            # Handle potential negative values due to floating point inaccuracies
            # Distances should be non-negative.
            d_ij_squared[d_ij_squared < 0] = 0

            # Update the fuzzy partition matrix U
            # U_ij = 1 / sum_k (d_ij_squared / d_ik_squared)^(2 / (m-1))
            # Avoid division by zero if a distance is exactly zero
            # Set to a very large number if d_ij_squared is 0 to make its inverse effectively 0
            d_ij_squared_safe = d_ij_squared.copy()
            d_ij_squared_safe[d_ij_squared_safe == 0] = 1e-10  # Replace 0 with small epsilon for division

            power_term = 2.0 / (fuzziness - 1.0)

            U_new = np.zeros_like(U)

            # Find samples that are perfectly similar to a cluster center (distance 0)
            # This means d_ij_squared[j, i] is exactly 0.
            # In this case, U_ji should be 1, and U_ki should be 0 for k != j.
            # If multiple clusters have 0 distance, distribute membership equally.

            # Iterate through each sample to handle potential zero distances
            for i in range(n_samples):
                # Find clusters where sample i has a distance of 0
                zero_dist_clusters_for_i = np.where(d_ij_squared[:, i] == 0)[0]

                if len(zero_dist_clusters_for_i) > 0:
                    # If there's at least one cluster with zero distance
                    # Assign full membership (or equally distributed if multiple)
                    U_new[zero_dist_clusters_for_i, i] = 1.0 / len(zero_dist_clusters_for_i)
                else:
                    # Normal update rule when no zero distances for this sample
                    # Denominator for U_ji: sum_k ( (d_ji) / (d_ki) )^(power_term)
                    # where d_ji is d_ij_squared[j, i] and d_ki is d_ij_squared[k, i]

                    # Numerator part for sample i (column vector): d_ij_squared[:, i] -> shape (n_clusters,)
                    # Denominator part for sample i (row vector): d_ij_squared[:, i] -> shape (n_clusters,)

                    # Create a matrix of ratios for sample i: ratio_jk_for_i[j, k] = d_ji / d_ki
                    # (n_clusters, 1) / (1, n_clusters) -> (n_clusters, n_clusters)
                    ratio_matrix_for_i = d_ij_squared_safe[:, i][:, np.newaxis] / d_ij_squared_safe[:, i][np.newaxis, :]

                    # Sum over k for the denominator of U_ji
                    denom_sum = np.sum(ratio_matrix_for_i ** (power_term), axis=1)  # Shape (n_clusters,)

                    U_new[:, i] = 1.0 / denom_sum
            U = U_new

            # Calculate objective function value for current iteration
            current_obj_func = np.sum(U_fuzz * d_ij_squared)
            self.obj_func_history_.append(current_obj_func)

            # Check for convergence
            if np.linalg.norm(U - U_old, ord='fro') < self.error:
                print(f"KFCM converged at iteration {iteration + 1}")
                break
        else:
            print(f"KFCM reached max_iter ({self.max_iter}) without converging to specified error.")

        self.U_ = U
        self.probability_matrix_ = self.U_.T
        return self


# # Assign samples to the cluster with the highest membership
# cluster_assignments = np.argmax(clusterer.U_, axis=0)
# print("\nFirst 10 Sample Cluster Assignments (based on max membership):\n", cluster_assignments[:10])
#
# print("\nObjective Function History (last 5 values):\n", clusterer.obj_func_history_[-5:])
#
# # You can further analyze kfcm_model.U_ and cluster_assignments
# # For bu_example, to get the number of samples in each "hard" cluster:
# unique_assignments, counts = np.unique(cluster_assignments, return_counts=True)
# print("\nCluster sizes (based on hard assignment):\n", dict(zip(unique_assignments, counts)))
#
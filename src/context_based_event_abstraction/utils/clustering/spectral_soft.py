import numpy as np
from sklearn.cluster import KMeans
from sklearn.manifold import SpectralEmbedding
from sklearn.metrics.pairwise import euclidean_distances, rbf_kernel  # Added rbf_kernel for bu_example


class SoftSpectralClustering:
    def __init__(self, n_clusters, n_init=10, random_state=None, gamma_for_soft_assign=None):
        """
        Initializes the custom spectral clustering model with soft output capabilities.

        Parameters
        ----------
        n_clusters : int
            The number of clusters to form.
        n_init : int, default=10
            Number of time the k-means algorithm is run with different centroid seeds.
            The final results is the best output of n_init consecutive runs in terms of inertia.
        random_state : int, RandomState instance or None, default=None
            Determines random number generation for k-means initialization.
        gamma_for_soft_assign : float or None, default=None
            Parameter for the RBF kernel used to convert distances to pseudo-probabilities.
            If None, a heuristic value is calculated based on the variance of cluster centers.
        """
        self.n_clusters = n_clusters
        self.n_init = n_init
        self.random_state = random_state
        self.gamma_for_soft_assign = gamma_for_soft_assign

        self.spectral_embedding_model = SpectralEmbedding(
            n_components=n_clusters,  # Number of eigenvectors to use for embedding
            affinity='precomputed',  # Crucial for using your similarity matrix
            random_state=random_state
        )
        self.kmeans_model = KMeans(
            n_clusters=n_clusters,
            n_init=n_init,
            random_state=random_state
        )

        self.embedding_ = None
        self.hard_labels_ = None
        self.probability_matrix_ = None

    def fit(self, X_affinity):
        """
        Fits the model to the precomputed similarity matrix.

        Parameters
        ----------
        X_affinity : array-like of shape (n_samples, n_samples)
            The precomputed similarity (affinity) matrix.
        """
        if X_affinity.shape[0] != X_affinity.shape[1]:
            raise ValueError("X_affinity must be a square similarity matrix.")

        # Step 1: Perform the spectral embedding using SpectralEmbedding
        # This will compute the Laplacian and its eigenvectors
        self.embedding_ = self.spectral_embedding_model.fit_transform(X_affinity)

        # Step 2: Apply K-Means to the spectral embedding to get hard labels
        self.kmeans_model.fit(self.embedding_)
        self.hard_labels_ = self.kmeans_model.labels_

        # Step 3: Calculate the "soft" probability matrix
        # Calculate squared Euclidean distances from each point to each K-Means centroid
        distances_sq = euclidean_distances(self.embedding_, self.kmeans_model.cluster_centers_, squared=True)

        # Determine gamma for the RBF kernel used for soft assignments
        if self.gamma_for_soft_assign is None:
            # Heuristic: inverse of (dimensions * variance of cluster centers in embedding space)
            # This aims to make the "spread" of the Gaussian reasonable relative to cluster spread
            # Adding a small epsilon to prevent division by zero if variance is tiny
            variance_estimate = np.mean(np.var(self.kmeans_model.cluster_centers_, axis=0))
            if variance_estimate < 1e-12:  # Handle very tight clusters / degenerate cases
                self.gamma_for_soft_assign = 1.0  # Fallback to a default
            else:
                self.gamma_for_soft_assign = 1.0 / (self.embedding_.shape[1] * variance_estimate + 1e-8)

        # Convert distances to "similarities" using a negative exponential (Gaussian-like)
        pseudo_probabilities = np.exp(-self.gamma_for_soft_assign * distances_sq)

        # Normalize rows to sum to 1, making them resemble probabilities
        # Handle cases where a row might sum to zero (e.g., all distances are extremely large)
        row_sums = np.sum(pseudo_probabilities, axis=1, keepdims=True)
        self.probability_matrix_ = pseudo_probabilities / (row_sums + 1e-8)  # Add epsilon for stability

        return self

    def fit_predict(self, X_affinity):
        """
        Fits the model and returns the hard cluster labels.
        """
        self.fit(X_affinity)
        return self.hard_labels_

    def get_hard_labels(self):
        """
        Returns the hard cluster labels after fitting.
        Raises an error if fit() has not been called.
        """
        if self.hard_labels_ is None:
            raise AttributeError("Model has not been fitted yet. Call fit() first.")
        return self.hard_labels_

    # def get_probability_matrix(self):
    #     """
    #     Returns the probability-like matrix representing soft cluster assignments.
    #     Each row sums to 1.
    #     Raises an error if fit() has not been called.
    #     """
    #     if self.probability_matrix_ is None:
    #         raise AttributeError("Model has not been fitted yet. Call fit() first.")
    #     return self.probability_matrix_

    def get_spectral_embedding(self):
        """
        Returns the spectral embedding (low-dimensional representation) of the data.
        Raises an error if fit() has not been called.
        """
        if self.embedding_ is None:
            raise AttributeError("Model has not been fitted yet. Call fit() first.")
        return self.embedding_


# # --- Example Usage ---
# if __name__ == '__main__':
#     # 1. Generate some synthetic data for demonstration
#     X = np.array([
#         [1, 1], [1.5, 1.5], [2, 1], [0.5, 0.5],
#         [8, 8], [8.5, 8.5], [9, 8], [7.5, 7.5],
#         [1, 8], [1.5, 8.5], [2, 8], [0.5, 7.5],
#         [4, 4], [4.5, 4.5], [5, 4]  # Adding a potential 3rd cluster for 3 clusters
#     ])
#
#     # 2. Create a precomputed non-Euclidean similarity matrix (e.g., RBF kernel)
#     # The 'gamma' parameter controls the width of the kernel.
#     # This is gamma for the *affinity matrix*, not the soft assignment step.
#     affinity_gamma = 0.5
#     similarity_matrix = rbf_kernel(X, gamma=affinity_gamma)
#
#     print("Similarity Matrix Shape:", similarity_matrix.shape)
#     # print("Similarity Matrix:\n", similarity_matrix)
#
#     # 3. Initialize and fit the custom SpectralClustering with soft output
#     # You can tune gamma_for_soft_assign if the default heuristic isn't good.
#     custom_spectral_model = SoftSpectralClustering(
#         n_clusters=3,
#         n_init=20,  # More inits for KMeans for better stability
#         random_state=42,
#         gamma_for_soft_assign=None  # Let the class calculate a heuristic gamma
#         # gamma_for_soft_assign=0.1 # Or set a specific value
#     )
#
#     custom_spectral_model.fit(similarity_matrix)
#
#     # 4. Get results
#     hard_labels = custom_spectral_model.get_hard_labels()
#     print("\nHard Cluster Labels:\n", hard_labels)
#
#     probability_matrix = custom_spectral_model.get_probability_matrix()
#     print("\nSoft Clustering Probability Matrix (approximate, first 5 rows):\n", probability_matrix[:5])
#     print("\nSum of rows in probability matrix (should be approx 1):\n", np.sum(probability_matrix, axis=1))
#
#     embedding = custom_spectral_model.get_spectral_embedding()
#     print("\nSpectral Embedding Shape:", embedding.shape)
#     print("First 5 rows of Spectral Embedding:\n", embedding[:5])
#
#     # Optional: Verify KMeans on embedding matches hard labels (up to cluster permutation)
#     # This just confirms our understanding, not strictly needed for the class to work.
#     temp_kmeans = KMeans(n_clusters=3, n_init=20, random_state=42)
#     temp_kmeans_labels = temp_kmeans.fit_predict(embedding)
#     print("\nKMeans labels on embedding (for verification):\n", temp_kmeans_labels)
#
#     # Simple check for cluster assignment consistency
#     # Note: K-Means is non-deterministic regarding label assignment order,
#     # so labels might be permuted, but the grouping should be the same.
#     # You can use adjusted_rand_score for a more robust comparison.
#     from sklearn.metrics import adjusted_rand_score
#
#     print(
#         f"Adjusted Rand Score (Custom vs KMeans on embedding): {adjusted_rand_score(hard_labels, temp_kmeans_labels):.4f}")
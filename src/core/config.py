from .base import BaseConfig, Singleton
from enum import Enum
from typing import Union, Callable, Dict, Any, Optional, Type, TypeVar
import numpy as np
from datetime import timedelta
from sklearn.cluster import SpectralClustering, AffinityPropagation, AgglomerativeClustering
from sklearn_extra.cluster import KMedoids
from sklearn.cluster import DBSCAN
from src.context_based_event_abstraction.utils.clustering.kfcm import KFCM
from src.context_based_event_abstraction.utils.clustering.spectral_soft import SoftSpectralClustering
from bidict import bidict

T = TypeVar('T', bound='ContextBasedConfig')
E = TypeVar('E', bound=Enum)


class ContextBasedConfig(BaseConfig, metaclass=Singleton):
    """Configuration for context with clean parameter names."""

    PARAM_NAMES = bidict({
        "window_type": "Window Type",
        "window_size": "Window Size",
        "cxt_attr": "Context Attribute",
        "struc_repre": "Structural Representation",
        # "aggre_func": "Distance Aggregation",
        "clustering_algo": "Clustering Algorithm",
        "clustering_type": "Clustering Type",
        "clustering_metrics": "Clustering Metrics Type",
        "discovery_threshold": "Discovery Threshold",
        "fallback_strategy": "Fallback Strategy"
})

    class WindowType(Enum):
        STEP, DURATION = "step", "duration"
        @property
        def display_name(self) -> str: return self.value.title()

    class StructuralRepresentation(Enum):
        SET, MULTISET, GRAPH = "set", "multiset", "graph"
        @property
        def display_name(self) -> str: return self.value.title()
        def __eq__(self, other: Any) -> bool: return self.value == other.lower() if isinstance(other, str) else super().__eq__(other)
        def __hash__(self): return hash(self.value)
    # class AbstractionType(Enum):
    #     INSTANCEDRIVEN = "instance-driven"
    #     CLASSDRIVEN = "class-driven"
    #
    #     @property
    #     def display_name(self) -> str:
    #         return self.value.title()

    class AggregationFunction(Enum):
        # MEAN, RMS, CUSTOM = "mean", "rms", "custom"
        MEAN, CUSTOM = "mean", "custom"

        @property
        def display_name(self) -> str:
            return self.value.upper() if self.value == 'rms' else self.value.title()

        def __call__(self, arr: np.ndarray) -> float:
            """Make the enum value callable like a function"""
            if self == self.CUSTOM:
                if not hasattr(self, '_custom_func'):
                    raise ValueError("Custom function must be set first using set_custom_function()")
                return self._custom_func(arr)

            if self == self.MEAN:
                return np.mean(arr)
            # elif self == self.RMS:
            #     return np.sqrt(np.mean(np.array(arr) ** 2))
            raise ValueError(f"No function implementation for {self}")

    class ClusteringAlgo(Enum):
        KFCM = "kfcm" # kernel fuzzy c-means
        SPECTRAL = "spectral"
        AFFINITY_PROPAGATION = "affinity-propagation"
        AGGLOMERATIVE = "agglomerative"
        DBSCAN = "dbscan"
        KMEDOIDS = "k-medoids"

        @property
        def display_name(self) -> str: return self.value.upper() if self.value == 'dbscan' else self.value.replace('_', ' ').title()

    class ClusteringType(Enum):
        SOFT, HARD = "soft", "hard"
        @property
        def display_name(self) -> str: return self.value.title()

    class ClusteringMetricsType(Enum):
        DISTANCE, SIMILARITY = "distance", "similarity"
        @property
        def display_name(self) -> str: return self.value.title()

    class InstanceIdentification(Enum):
        NAIVE_PROJECTION, CONTINUOUS_CUTTING = 'naive_projection', 'continuous_cutting'
        @property
        def display_name(self) -> str: return self.value.title()

    def __init__(self,
                 window_size: Optional[Union[int, timedelta]] = None,
                 cxt_attr: str = 'concept:name',
                 struc_repre: Union[str, StructuralRepresentation] = StructuralRepresentation.SET,
                 aggre_func: Union[str, AggregationFunction] = AggregationFunction.MEAN,
                 discovery_threshold: float = 0, #0.8,
                 clustering_algo: Union[str, ClusteringAlgo] = ClusteringAlgo.AGGLOMERATIVE,
                 clustering_type: Union[str, ClusteringType] = ClusteringType.HARD,
                 instance_identification: str = InstanceIdentification.CONTINUOUS_CUTTING,
                 fallback_strategy: str = 'csv-wsv',
                 **kwargs):
        self.kwargs = kwargs

        self._window_size = None
        self._window_type = None
        self._cxt_attr = None
        self._struc_repre = None
        self._aggre_func = None
        self._clustering_type = None
        self._clustering_algo = None
        self._clustering_metrics = None
        self._discovery_threshold = None
        self._instance_identification = None
        self._fallback_strategy = None

        self.window_size = window_size
        self.cxt_attr = cxt_attr
        self.struc_repre = struc_repre
        self.aggre_func = aggre_func
        self.clustering_type = clustering_type
        self.clustering_algo = clustering_algo
        self.discovery_threshold = discovery_threshold
        self.instance_identification = instance_identification
        self.fallback_strategy = fallback_strategy

        self._exp_context_extraction: bool = False
        self._exp_abstr_class_discovery: bool = False


    @property
    def window_size(self) -> Union[int, timedelta]: return self._window_size
    @window_size.setter
    def window_size(self, value: Union[int, timedelta]):
        if isinstance(value, int):
            if value <= 0: raise ValueError("Window size in steps must be positive")
            self._window_type = self.WindowType.STEP
        elif isinstance(value, timedelta):
            if value <= timedelta(0): raise ValueError("Window duration must be positive")
            self._window_type = self.WindowType.DURATION
        else: raise TypeError("Window size must be integer (steps) or timedelta (duration)")
        self._window_size = value

    @property
    def window_type(self) -> WindowType: return self._window_type

    @property
    def cxt_attr(self) -> str: return self._cxt_attr
    @cxt_attr.setter
    def cxt_attr(self, value: str):
        if not isinstance(value, str) or not value.strip(): raise ValueError("Context attribute must be a non-empty string")
        self._cxt_attr = value.strip()

    @property
    def struc_repre(self) -> StructuralRepresentation: return self._struc_repre
    @struc_repre.setter
    def struc_repre(self, value: Union[str, StructuralRepresentation]): self._struc_repre = self._validate_enum(value, self.StructuralRepresentation, "structural representation")

    @property
    def aggre_func(self) -> AggregationFunction: return self._aggre_func_enum
    @aggre_func.setter
    def aggre_func(self, value: Union[str, AggregationFunction]) -> None: self._aggre_func_enum = self._validate_enum(value, self.AggregationFunction, "aggre_func")

    @property
    def discovery_threshold(self): return self._discovery_threshold
    @discovery_threshold.setter
    def discovery_threshold(self, value: float):
        if 0 <= value <= 1: self._discovery_threshold = value
        else:
            raise ValueError("Abstraction class extraction threshold must be between 0 and 1 (inclusive).")

    @property
    def clustering_algo(self) -> ClusteringAlgo: return self._clustering_algo

    @clustering_algo.setter
    def clustering_algo(self, value: Union[str, ClusteringAlgo]):
        algo = self._validate_enum(value, self.ClusteringAlgo, "clustering algorithm")
        self._clustering_algo = algo

        # Set defaults based on algorithm
        defaults = {
            self.ClusteringAlgo.KFCM: dict(n_clusters=3, fuzziness=2, max_iter=100, error=0.005),
            self.ClusteringAlgo.SPECTRAL: dict(n_clusters=3, affinity='precomputed', assign_labels='kmeans', n_init=10),
            self.ClusteringAlgo.AFFINITY_PROPAGATION: dict(damping=0.7, max_iter=250, affinity='precomputed', convergence_iter=15),
            self.ClusteringAlgo.AGGLOMERATIVE: dict(n_clusters=3, linkage='average', affinity='precomputed', connectivity=None),
            self.ClusteringAlgo.DBSCAN: dict(eps=0.5, min_samples=5, metric='precomputed', algorithm='auto'),
            self.ClusteringAlgo.KMEDOIDS: dict(n_clusters=3, metric='precomputed', method='pam', init='random')
        }
        self.kwargs.update(defaults.get(algo, {}))

        # Set clustering metrics (similarity/distance) and validate
        metrics_map = {
            self.ClusteringAlgo.KFCM: self.ClusteringMetricsType.SIMILARITY,
            self.ClusteringAlgo.SPECTRAL: self.ClusteringMetricsType.SIMILARITY,
            self.ClusteringAlgo.AFFINITY_PROPAGATION: self.ClusteringMetricsType.SIMILARITY,
            self.ClusteringAlgo.AGGLOMERATIVE: self.ClusteringMetricsType.DISTANCE,
            self.ClusteringAlgo.DBSCAN: self.ClusteringMetricsType.DISTANCE,
            self.ClusteringAlgo.KMEDOIDS: self.ClusteringMetricsType.DISTANCE
        }
        required_metrics = metrics_map.get(algo)
        if required_metrics:
            if not self._clustering_metrics:
                self._clustering_metrics = required_metrics
            elif self._clustering_metrics != required_metrics:
                raise ValueError(f"Requires {required_metrics} matrix")


        # Set clustering type (soft/hard) and validate
        type_map = {
            self.ClusteringAlgo.KFCM: self.ClusteringType.SOFT,
            self.ClusteringAlgo.SPECTRAL: self.ClusteringType.SOFT, # both
            self.ClusteringAlgo.AFFINITY_PROPAGATION: self.ClusteringType.HARD,
            self.ClusteringAlgo.AGGLOMERATIVE: self.ClusteringType.HARD,
            self.ClusteringAlgo.DBSCAN: self.ClusteringType.HARD,
            self.ClusteringAlgo.KMEDOIDS: self.ClusteringType.HARD
        }
        required_type = type_map.get(algo)
        if required_type:
            if self._clustering_type is None: self._clustering_type = required_type
            elif self._clustering_type != required_type:
                if algo != self.ClusteringAlgo.SPECTRAL:
                    raise ValueError(f"Must be {required_type} clustering")

    @property
    def clustering_type(self) -> ClusteringType: return self._clustering_type
    @clustering_type.setter
    def clustering_type(self, value: Union[str, ClusteringType]):
        self._clustering_type = self._validate_enum(value, self.ClusteringType, "clustering type")

    @property
    def clustering_metrics(self) -> ClusteringMetricsType: return self._clustering_metrics

    @property
    def instance_identification(self) -> InstanceIdentification: return self._instance_identification
    @instance_identification.setter
    def instance_identification(self, value: Union[str, instance_identification]): self._instance_identification = value

    def set_custom_function(self, func: Callable[[np.ndarray], float]) -> None:
        """Set a custom aggregation function."""
        if not callable(func):
            raise TypeError("Custom function must be callable")
        self.AggregationFunction.CUSTOM._custom_func = func
        self._aggre_func_enum = self.AggregationFunction.CUSTOM

    def clustering_constructor(self) -> Any:
        if self.clustering_algo == self.ClusteringAlgo.KFCM:
            return KFCM(
                n_clusters=self.kwargs['n_clusters'], max_iter=self.kwargs['max_iter'],
                fuzziness=self.kwargs['fuzziness'], error=self.kwargs['error'])
        elif self.clustering_algo == self.ClusteringAlgo.SPECTRAL:
            if self.clustering_type == self.ClusteringType.HARD:
                return SpectralClustering(
                    n_clusters=self.kwargs['n_clusters'], affinity='precomputed',
                    assign_labels=self.kwargs['assign_labels'], n_init=self.kwargs['n_init'],
                    random_state=self.kwargs.get('random_state', None))
            elif self.clustering_type == self.ClusteringType.SOFT:
                return SoftSpectralClustering(
                    n_clusters=self.kwargs['n_clusters'], n_init=self.kwargs['n_init'],  # More inits for KMeans for better stability
                    random_state=self.kwargs.get('random_state', None), gamma_for_soft_assign=self.kwargs.get('gamma_for_soft_assign', None))
        elif self.clustering_algo == self.ClusteringAlgo.AFFINITY_PROPAGATION:
            return AffinityPropagation(
                damping=self.kwargs['damping'], max_iter=self.kwargs['max_iter'],
                affinity='precomputed', convergence_iter=self.kwargs['convergence_iter'],
                random_state=self.kwargs.get('random_state', None))
        elif self.clustering_algo == self.ClusteringAlgo.AGGLOMERATIVE:
            return AgglomerativeClustering(
                n_clusters=self.kwargs['n_clusters'], metric='precomputed',
                linkage=self.kwargs['linkage'], connectivity=self.kwargs['connectivity'])
        elif self.clustering_algo == self.ClusteringAlgo.DBSCAN:
            return DBSCAN(
                eps=self.kwargs['eps'], min_samples=self.kwargs['min_samples'],
                metric='precomputed', algorithm=self.kwargs['algorithm'])
        elif self.clustering_algo == self.ClusteringAlgo.KMEDOIDS:
            return KMedoids(
                n_clusters=self.kwargs['n_clusters'], metric='precomputed',
                method=self.kwargs['method'], init=self.kwargs['init'],
                random_state=self.kwargs.get('random_state', None))
        raise ValueError(f"Unsupported clustering algorithm: {self.clustering_algo}")

    # def _get_aggre_func_from_str(self, func_str: str) -> Callable[[np.ndarray], float]:
    #     """Convert string to aggregation function."""
    #     try:
    #         enum_value = self.AggregationFunction(func_str.lower())
    #         if func := enum_value.get_function():
    #             return func
    #         raise ValueError(f"No function implementation for {func_str}")
    #     except ValueError:
    #         valid = [e.value for e in self.AggregationFunction if e != self.AggregationFunction.CUSTOM]
    #         raise ValueError(f"Must be one of: {valid} or a custom function") from None

    # def _get_aggre_func_from_enum(self, enum_value: 'AggregationFunction') -> Callable[[np.ndarray], float]:
    #     """Get function from enum value."""
    #     if enum_value == self.AggregationFunction.CUSTOM:
    #         if self._aggre_func is None:
    #             raise ValueError("Custom function must be set before using CUSTOM enum")
    #         return self._aggre_func
    #
    #     if func := enum_value.get_function():
    #         return func
    #     raise ValueError(f"No function implementation for {enum_value}")

    # def _validate_callable(self, func: Callable) -> None:
    #     """Validate that a callable has the correct signature."""
    #     try:
    #         test_arr = np.array([1.0, 2.0, 3.0])
    #         result = func(test_arr)
    #         if not isinstance(result, (float, int)):
    #             raise TypeError("Aggregation function must return numeric value")
    #     except Exception as e:
    #         raise ValueError(
    #             "Invalid aggregation function: must accept numpy array "
    #             f"and return float. Error: {str(e)}"
    #         ) from e

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to a serializable dictionary."""
        param_context_extraction = ['window_type', 'window_size', 'cxt_attr', 'struc_repre']
        param_abstr_class_discovery = ['clustering_algo', 'clustering_type', 'clustering_metrics', 'discovery_threshold']

        # Determine which parameters to export
        if self._exp_context_extraction: params = param_context_extraction
        elif self._exp_abstr_class_discovery: params = param_context_extraction + param_abstr_class_discovery
        else: params = list(self.PARAM_NAMES.keys())  # all parameters

        result = {}

        for param in params:
            value = getattr(self, param)
            # param_name = self.PARAM_NAMES[param]
            param_name = param
            # Handle special cases for serialization
            if param == 'window_size' and isinstance(value, timedelta):
                result[param_name] = str(value)
            elif hasattr(value, 'value'):  # Handle Enum types
                result[param_name] = value.value
            else:
                result[param_name] = value
        return result

        # params = self.PARAM_NAMES.keys() # all parameters
        #
        # if self._exp_context_extraction: params = param_context_extraction
        # if self._exp_abstr_class_discovery: params = param_context_extraction+param_abstr_class_discovery
        #
        # return {
        #     "window_size": (
        #         self.window_size.total_seconds()
        #         if isinstance(self.window_size, timedelta)
        #         else self.window_size
        #     ),
        #     "window_type": self.window_type.value,
        #     "cxt_attr": self.cxt_attr,
        #     "struc_repre": self.struc_repre.value
        # }

    # @classmethod
    # def from_dict(cls, data: Dict[str, Any]) -> 'Config':
    #     """Create configuration from dictionary."""
    #     window_size = data["window_size"]
    #     if "window_type" in data and data["window_type"] == cls.WindowType.DURATION.value:
    #         window_size = timedelta(seconds=window_size)
    #     return cls(
    #         window_size=window_size,
    #         cxt_attr=data.get("cxt_attr", "concept:name"),
    #         struc_repre=data.get("struc_repre", "set")
    #     )

    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
        """Create configuration from dictionary."""
        window_size = data["window_size"]
        if "window_type" in data and data["window_type"] == cls.WindowType.DURATION.value:
            window_size = timedelta(seconds=window_size)

        init_args = {
            "window_size": window_size,
            "cxt_attr": data.get("cxt_attr", cls.DEFAULT_CXT_ATTR),
            "struc_repre": data.get("struc_repre", cls.DEFAULT_STRUCT_REPRE.value)
        }

        if cls == InstanceDrivenConfig:
            init_args.update({
                "initialization_threshold": data.get("initialization_threshold"),
                "cbv_threshold": data.get("cbv_threshold", 0.5),
                "wsv_threshold": data.get("wsv_threshold", 0.2)
            })

        return cls(**init_args)

    def __repr__(self) -> str:
        """Unambiguous representation for developers."""
        # func_name = (
        #     self._aggre_func.__name__
        #     if hasattr(self._aggre_func, '__name__')
        #     else repr(self._aggre_func))
        params = [
            f"window_size={repr(self.window_size)}",
            f"window_type={repr(self.window_type)}",
            f"cxt_attr={repr(self.cxt_attr)}",
            f"struc_repre={repr(self.struc_repre)}",
            f"clustering_algo={repr(self.clustering_algo)}"
            f"clustering_type={repr(self.clustering_type)}"
            # f"aggre_func={repr(self.func_name)}"
        ]
        return f"ConfigContext({', '.join(params)})"

    def __str__(self) -> str:
        """User-friendly string representation."""
        window_size_str = (
            f"{self.window_size.total_seconds()} sec"
            if isinstance(self.window_size, timedelta)
            else str(self.window_size)
        )

        # aggre_func_str = (
        #     self._aggre_func.__name__
        #     if hasattr(self._aggre_func, '__name__')
        #     else "custom_function")

        return (
            f"ConfigContext:\n"
            f"  Window: {window_size_str} ({self.window_type.display_name})\n"
            f"  Context Attribute: '{self.cxt_attr}'\n"
            f"  Representation: {self.struc_repre.display_name}\n"
            f"  Clustering Algo: {self.clustering_algo.display_name}\n"
            f"  Clustering Type: {self.clustering_type.display_name}\n"
            # f"  Aggregation Function: {aggre_func_str} ({self.aggre_func.display_name})\n"
        )


class ClassDrivenConfig(ContextBasedConfig):

    """Configuration for class-driven event abstraction."""
    PARAM_NAMES = {
        **ContextBasedConfig.PARAM_NAMES,
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def name(self) -> str:
        return 'ClassDriven'



class InstanceDrivenConfig(ContextBasedConfig):
    """Configuration for instance-driven event abstraction."""
    PARAM_NAMES = {
        **ContextBasedConfig.PARAM_NAMES,
        "initialization_threshold": "Initialization Threshold",
        "cbv_threshold": "Context-Based Voting (CBV) Threshold",
        "wsv_threshold": "Weighted Surrounding Voting (WSV) Threshold",
    }

    def __init__(self,
                 initialization_threshold: Optional[float] = 0.5,
                 cbv_threshold: float = 0.5, # 0.5
                 wsv_threshold: float = 0.5, # 0.2
                 **kwargs):
        super().__init__(**kwargs)
        self._initialization_threshold = None
        self._cbv_threshold = None
        self._wsv_threshold = None

        self.initialization_threshold = initialization_threshold or self.discovery_threshold
        self.cbv_threshold = cbv_threshold
        self.wsv_threshold = wsv_threshold

    @property
    def initialization_threshold(self) -> float: return self._initialization_threshold

    @initialization_threshold.setter
    def initialization_threshold(self, value: float):
        if not 0 <= value <= 1: raise ValueError("Threshold must be between 0 and 1")
        if value < self._discovery_threshold: raise ValueError("Initialization threshold should be >= discovery threshold")
        self._initialization_threshold = value

    @property
    def cbv_threshold(self): return self._cbv_threshold

    @cbv_threshold.setter
    def cbv_threshold(self, value):
        if not 0 <= value <= 1: raise ValueError("Threshold must be between 0 and 1")
        self._cbv_threshold = value

    @property
    def wsv_threshold(self): return self._wsv_threshold

    @wsv_threshold.setter
    def wsv_threshold(self, value: float):
        if not 0 <= value <= 1: raise ValueError("Abstraction mapping WSV threshold must be between 0 and 1 (inclusive) ")
        self._wsv_threshold = value

# def test_singleton_implementation():
#     print("=== Testing Singleton Pattern Implementation ===")
#
#     # Test 1: Basic Singleton behavior for ConfigContext
#     print("\nTest 1: ConfigContext Singleton Behavior")
#     ha1 = ConfigContext(window_size=5, aggre_func='mean')
#     ha2 = ConfigContext(window_size=3, aggre_func='rms')
#
#     print(f"ha1 aggre_func: {ha1.aggre_func.__name__}")  # Should be 'mean'
#     print(f"ha2 aggre_func: {ha2.aggre_func.__name__}")  # Should be 'mean' (same instance)
#     print(f"Same instance? {ha1 is ha2}")  # Should be True
#
#     # Test 2: Basic Singleton behavior for ConfigContext
#     print("\nTest 2: ConfigContext Singleton Behavior")
#     inst1 = ConfigContext(window_size=5)
#     inst2 = ConfigContext(window_size=7)
#
#     print(f"inst1 window: {inst1.window_size}")  # Should be 5
#     print(f"inst2 window: {inst2.window_size}")  # Should be 5 (same instance)
#     print(f"Same instance? {inst1 is inst2}")  # Should be True
#
#     inst2.window_size = timedelta(seconds=30)
#     print(f"inst1 window: {inst1.window_type}")  # Should be 7
#     print(f"inst1 window: {inst1.window_size}")  # Should be 7 (same instance)
#
#     # Test 3: Different core classes don't interfere
#     print("\nTest 3: Different Config Classes Are Independent")
#     print(f"ha1 is inst1? {ha1 is inst1}")  # Should be False
#     print(f"ha2 is inst2? {ha2 is inst2}")  # Should be False
#
#     # Test 4: Verify initialization protection
#     print("\nTest 4: Initialization Protection")
#     ha3 = ConfigContext('rms')  # Shouldn't change the existing instance
#     print(f"ha3 aggre_func: {ha3.aggre_func.__name__}")  # Should still be 'mean'
#
#     # Test 5: Verify method calls work correctly
#     print("\nTest 5: Method Functionality")
#     test_array = np.array([1, 2, 3])
#     print(f"ha1 aggregation result: {ha1.aggre_func(test_array)}")  # Should be 2.0 (mean)
#
#     # Change through property (should affect all references)
#     ha1.aggre_func = 'rms'
#     print("\nAfter changing ha1 to RMS:")
#     print(f"ha1 aggre_func: {ha1.aggre_func.__name__}")  # Should be 'root_mean_square'
#     print(f"ha2 aggre_func: {ha2.aggre_func.__name__}")  # Should match ha1
#     print(f"ha2 aggregation result: {ha2.aggre_func(test_array)}")  # Should be ~2.16 (RMS)
#
#     # Test 6: Verify base class functionality
#     print("\nTest 6: Base Class Functionality")
#     print(f"ha1 param name: {ha1.get_param_name('aggre_func')}")  # Should be "Aggregation Function"
#     print(f"inst1 param name: {inst1.get_param_name('threshold')}")  # Should be "Detection Threshold"
#
#     # Test 7: Custom function test
#     print("\nTest 7: Custom Function Handling")
#     try:
#         ha_custom = ConfigContext(np.median)
#         print("Custom function set successfully")
#         print(f"Median test: {ha_custom.aggre_func(test_array)}")  # Should be 2.0
#     except Exception as e:
#         print(f"Error setting custom function: {e}")

from src.core.config import ContextBasedConfig, ClassDrivenConfig, InstanceDrivenConfig
from .surrounding_retrieval import algorithm as surrounding_retrieval_algo
from .structural_conversion import algorithm as structural_conversion_algo
from src.objects.log.hierarchical_log import HierarchicalLog
from src.context_based_event_abstraction.typing import Context
from src.context_based_event_abstraction.context_extraction.context_extractor import CONTEXTEXTRACTOR_MAP


def apply(hlog: HierarchicalLog) -> Context:
    config = ContextBasedConfig.instance()

    surrounding_instances = surrounding_retrieval_algo.apply(hlog)
    surrounding_representations = structural_conversion_algo.apply(surrounding_instances, hlog)

    cxt_extractor = CONTEXTEXTRACTOR_MAP[type(config)]
    return cxt_extractor.define_context(surrounding_representations)

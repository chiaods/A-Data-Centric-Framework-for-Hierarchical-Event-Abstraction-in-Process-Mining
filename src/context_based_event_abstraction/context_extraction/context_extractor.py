from abc import ABC, abstractmethod
from src.core.config import ClassDrivenConfig, InstanceDrivenConfig
from src.context_based_event_abstraction.typing import Context
from src.context_based_event_abstraction.context_extraction.context_definition import algorithm as context_definition_algo


class ContextExtractor(ABC):
    """Abstract strategy interface for context extraction."""
    @abstractmethod
    def define_context(self, surrounding_representations) -> Context:
        pass


class ClassDrivenContextExtractor(ContextExtractor):
    """Class-driven context extraction."""
    def define_context(self, surrounding_representations) -> Context:
        return context_definition_algo.apply(surrounding_representations)


class InstanceDrivenContextExtractor(ContextExtractor):
    """Instance-driven context extraction."""
    def define_context(self, surrounding_representations) -> Context:
        return surrounding_representations


# Mapping config type to strategy
CONTEXTEXTRACTOR_MAP = {
    ClassDrivenConfig: ClassDrivenContextExtractor(),
    InstanceDrivenConfig: InstanceDrivenContextExtractor(),
}

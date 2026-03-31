from enum import Enum
from typing import Union
from .config import ContextBasedConfig, ClassDrivenConfig, InstanceDrivenConfig


class AbstractionType(Enum):
    INSTANCEDRIVEN = "instance-driven"
    CLASSDRIVEN = "class-driven"

    @property
    def display_name(self) -> str:
        return self.value.title()


def create_config(abstraction_type: Union[AbstractionType, str] = AbstractionType.CLASSDRIVEN, **kwargs) -> ContextBasedConfig:
    """Factory function that returns properly typed configs"""
    if isinstance(abstraction_type, str):
        try:
            abstraction_type = AbstractionType(abstraction_type.lower())
        except ValueError:
            raise ValueError(
                f"Unknown abstraction type: {abstraction_type}. "
                f"Must be one of: {[e.value for e in AbstractionType]}"
            )

    config_class = {
        AbstractionType.CLASSDRIVEN: ClassDrivenConfig,
        AbstractionType.INSTANCEDRIVEN: InstanceDrivenConfig
    }[abstraction_type]

    return config_class(**kwargs)


    # match abstraction_type.lower():
    #     case "class-driven":
    #         return ClassDrivenConfig(**kwargs)
    #     case "instance-driven":
    #         return InstanceDrivenConfig(**kwargs)
    #     case _:
    #         raise ValueError(f"Unknown abstraction type: {abstraction_type}")
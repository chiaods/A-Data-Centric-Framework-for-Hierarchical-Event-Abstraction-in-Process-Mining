from datetime import timedelta
from enum import Enum
from typing import Union, Callable, Dict, Type, Any
import numpy as np


class Singleton(type):
    _instances = {}
    _production_mode = True  # Default to production mode

    @classmethod
    def set_production_mode(cls, production: bool = True):
        """Set whether to use singleton behavior (production mode) or not (experimental mode)."""
        cls._production_mode = production
        if not production:
            cls._instances.clear()  # Clear instances when switching to experimental mode

    def instance(cls):
        """Get existing singleton instance"""
        if cls not in cls._instances:
            raise RuntimeError(f"{cls.__name__} not initialized yet")
        return cls._instances[cls]

    def __call__(cls, *args, **kwargs):
        if not cls._production_mode or cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            if cls._production_mode:
                cls._instances[cls] = instance
            # ✅ also register for base class if applicable
            for base in cls.__mro__[1:]:
                if isinstance(base, Singleton):
                    cls._instances[base] = instance
            return instance
        return cls._instances[cls]


class BaseConfig:
    """Base class for configuration with common functionality."""

    PARAM_NAMES: Dict[str, str] = {}

    def get_param_name(self, param: str) -> str:
        """Get display name for a parameter."""
        return self.PARAM_NAMES.get(param, param.replace("_", " ").title())

    def _validate_enum(self, value: Union[str, Enum], enum_class: Type[Enum], param_name: str) -> Enum:
        """Helper to validate and convert enum values."""
        if isinstance(value, str):
            try:
                return enum_class(value.lower())
            except ValueError:
                valid_values = [e.value for e in enum_class]
                raise ValueError(
                    f"Invalid {param_name} '{value}'. Must be one of: {valid_values}"
                ) from None
        elif isinstance(value, enum_class):
            return value
        raise TypeError(
            f"Invalid type {type(value)} for {param_name}. "
            f"Must be str or {enum_class.__name__}"
        )

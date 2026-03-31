from typing import Any, Set, Dict, Optional

from typing import Dict, Any, Set, Optional, List
from pm4py.objects.log.obj import Event


# def normalize_attr_name(attr_name: str) -> str:
#     """Convert external-style keys like 'concept:name' to internal 'concept_name'."""
#     return attr_name.replace(":", "_").replace(" ", "_")

def normalize_xes_attr_name(attr_name: str) -> str:
    """Convert external-style keys like 'concept:name' to internal 'concept_name'."""
    return attr_name.replace(":", "_")


def synchronize_attribute(obj: object, elements: List[Any], attr_name_in_obj: str,
                          attr_name_in_elements: str, attr_val: Optional[Any]):
    """Synchronize case attributes with instances."""
    first_elem = elements[0]

    # Determine concept_name
    if attr_val is not None:
        setattr(obj, attr_name_in_obj, attr_val)
        # Validate consistency
        if getattr(first_elem, attr_name_in_elements) and getattr(first_elem, attr_name_in_elements) != attr_val:
            raise ValueError(
                f"Provided {attr_name_in_obj} '{attr_val}' conflicts with "
                f"instance {attr_name_in_elements} '{getattr(first_elem, attr_name_in_elements)}'"
            )
        # Propagate attribute to elements
        if getattr(first_elem, attr_name_in_elements) is None:
            for elem in elements:
                setattr(elem, attr_name_in_elements, attr_val)

    elif getattr(first_elem, attr_name_in_elements) is not None:
        setattr(obj, attr_name_in_obj, getattr(first_elem, attr_name_in_elements))
    else:
        raise ValueError(f"{attr_name_in_obj} must be provided or available from underlying elements")


from src.objects.log.hierarchical_log import HierarchicalLog
from . import initialization, expansion
from .voting import base as voting
from . import fallback
from src.context_based_event_abstraction.typing import Memberships


def apply(hlog: HierarchicalLog, memberships: Memberships, distance_dicto, name2abstractionclass_mapping):
    initialization.apply(hlog, memberships)
    expansion.apply(hlog, distance_dicto, name2abstractionclass_mapping)
    voting.apply(hlog, distance_dicto, name2abstractionclass_mapping)
    fallback.apply(hlog, name2abstractionclass_mapping)
from src.objects.log.hierarchical_log import HierarchicalLog
from . import context_based_voting, weighted_surrounding_voting


def apply(hlog: HierarchicalLog, distance_dicto, name2abstractionclass_mapping):
    context_based_voting.apply(hlog, distance_dicto, name2abstractionclass_mapping)
    weighted_surrounding_voting.apply(hlog, name2abstractionclass_mapping)
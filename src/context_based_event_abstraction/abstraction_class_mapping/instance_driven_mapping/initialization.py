from src.objects.log.hierarchical_log import HierarchicalLog
from src.core.config import ContextBasedConfig
from src.context_based_event_abstraction.typing import Memberships


def apply(hlog: HierarchicalLog, memberships: Memberships):
    config = ContextBasedConfig.instance()
    init_thres = config.initialization_threshold

    for hcase in hlog:
        for hinstance in hcase:
            probs = memberships.get(hinstance)
            if probs is None:
                continue

            valid_ac_names = [ac_name for (ac_name, ac, prob) in probs if
                              ac_name is not None and prob > init_thres]

            if len(valid_ac_names) == 1:
                hinstance._abstr_class = valid_ac_names[0]

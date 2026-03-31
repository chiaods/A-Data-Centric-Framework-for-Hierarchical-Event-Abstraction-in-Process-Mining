from src.objects.log.hierarchical_log import HierarchicalLog
from ..util import is_log_mapping_complete, is_case_mapping_complete, get_unmapped_instances
import random


def apply(hlog: HierarchicalLog, name2abstractionclass_mapping):
    if is_log_mapping_complete(hlog):
        return

    for hcase in hlog:
        if is_case_mapping_complete(hcase):
            continue
        unmapped_instances = get_unmapped_instances(hcase)
        for hinstance in unmapped_instances:
            if hasattr(hinstance, '_abstr_class') and not hinstance._abstr_class:
                # valid_acnames = {acname for acname, fs in name2abstractionclass_mapping.items()
                #                  if hinstance.concept_name in fs}
                valid_acnames = set()
                for acname, fs in name2abstractionclass_mapping.items():
                    for old_acname in fs:
                        if set(hinstance.concept_name.split('@@')).issubset(set(old_acname.split('@@'))):
                            valid_acnames.add(acname)
                            break
                if len(valid_acnames) > 0:
                    hinstance._abstr_class = random.choice(list(valid_acnames))
                else:
                    hinstance._abstr_class = hinstance.concept_name



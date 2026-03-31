import copy
from typing import List, Dict, Tuple
from collections import defaultdict
from src.objects.log.hierarchical_log import HierarchicalLogFactory, HierarchicalLog
from src.objects.log.hierarchical_case import HierarchicalCaseFactory, HierarchicalCase
from src.objects.log.hierarchical_instance import HierarchicalInstanceFactory, HierarchicalInstance
from src.core.config import ContextBasedConfig
from . import naive_projection, continuous_cutting
from src.context_based_event_abstraction.abstraction_instance_identification.define_hcase_relations import base as define_hcase_relations


def apply(hlog: HierarchicalLog) -> Tuple[HierarchicalLog, Dict[str, HierarchicalLog]]:
    elevated_hinst_id = max([int(hinst.concept_instance) for hcase in hlog for hinst in hcase]) + 1 # ToDo: This can be saved with Hierarchy class

    hinstance_stream = []
    class_logs = defaultdict(list)

    for hcase in hlog:

        abstr_instances = extract_abstr_instances(hcase)

        for hinstances in abstr_instances:

            class_hcase = create_class_hcase(hinstances, hcase, len(class_logs[hinstances[0]._abstr_class])+1)
            class_logs[hinstances[0]._abstr_class].append(class_hcase)

            elevated_hinstance = HierarchicalInstanceFactory.from_hinstances(hinstances=hinstances,
                                                                             concept_instance=str(elevated_hinst_id),
                                                                             concept_name=hinstances[0]._abstr_class,
                                                                             case_concept_name=hcase.concept_name)
            elevated_hinst_id += 1 # ToDo: use class
            hinstance_stream.append(elevated_hinstance)

    class_logs = {class_name: HierarchicalLogFactory.from_hcases(hcases=hcases, hierarchy_level=hlog.hierarchy_level) for class_name, hcases in class_logs.items()}
    elevated_log = HierarchicalLogFactory.from_hinst_stream(hinstance_stream=hinstance_stream)
    define_hlog_relations(elevated_log, hlog)
    return elevated_log, class_logs


def create_class_hcase(hinstances: List[HierarchicalInstance], hcase: HierarchicalCase, cnt: int) -> HierarchicalCase:

    case_concept_name = hcase.concept_name + '-' + str(cnt)
    hinstances_new = [copy.deepcopy(hinst) for hinst in hinstances]

    for hinst in hinstances_new:
        hinst.update_case_concept_name(case_concept_name)

    if hcase.hierarchy_level > 0:
        relations_str_old = [(src_hist.concept_instance, dest_hist.concept_instance)
                             for (src_hist, dest_hist) in hcase.relations
                             if src_hist in hinstances and dest_hist in hinstances]
        relations = []
        for (src_concept_instance, dest_concept_instance) in relations_str_old:
            src_hist = [hinst for hinst in hinstances_new if hinst.concept_instance == src_concept_instance][0]
            dest_hist = [hinst for hinst in hinstances_new if hinst.concept_instance == dest_concept_instance][0]
            relations.append((src_hist, dest_hist))
        return HierarchicalCaseFactory.from_hinstances(hinstances=hinstances_new, relations=relations,
                                                       concept_name=case_concept_name)
    elif hcase.hierarchy_level == 0:
        return HierarchicalCaseFactory.from_hinstances(hinstances=hinstances_new, concept_name=case_concept_name)


def extract_abstr_instances(hcase: HierarchicalCase) -> List[List[HierarchicalInstance]]:
    config = ContextBasedConfig.instance()
    if config.instance_identification == ContextBasedConfig.InstanceIdentification.NAIVE_PROJECTION:
        return naive_projection.apply(hcase)
    elif config.instance_identification == ContextBasedConfig.InstanceIdentification.CONTINUOUS_CUTTING:
        return continuous_cutting.apply(hcase)


def define_hlog_relations(elevated_log: HierarchicalLog, hlog: HierarchicalLog):
    for elevated_hcase in elevated_log:
        hcase = hlog.hcase_map[elevated_hcase.concept_name]
        define_hcase_relations.apply(hcase, elevated_hcase)
import pandas as pd
from src.objects.log.hierarchical_log import HierarchicalLog
from src.objects.log.hierarchical_case import HierarchicalCase, HierarchicalCaseFactory
from src.objects.log.hierarchical_instance import HierarchicalInstance
from typing import List, Optional
from src.objects.log.hierarchical_instance import HierarchicalInstanceFactory
from src.objects.log.hierarchical_log import HierarchicalLogFactory


def apply(instances_df: pd.DataFrame, relations_df: Optional[pd.DataFrame] = None, hierarchy_level: Optional[int] = None) -> HierarchicalLog:
    """Construct a hierarchical log from instances and their relations.

    Args:
        instances_df: DataFrame containing instance data with 'case:concept:name' column
        relations_df: DataFrame containing relation data between instances

    Returns:
        HierarchicalLog: The constructed hierarchical log
    """
    hierarchical_cases = []
    for case_concept_name, case_instances_df in instances_df.groupby('case:concept:name'):
        instances = construct_instances(case_instances_df)
        if hierarchy_level == 0:
            # hierarchical_case = HierarchicalCase(instances=instances, hierarchy_level=hierarchy_level)
            # hierarchical_case.define_relations()
            hierarchical_case = HierarchicalCaseFactory.from_hinstances(hinstances=instances, hierarchy_level=hierarchy_level)
        elif hierarchy_level > 0:
            # if relations_df is not None and not relations_df.empty:
            if not relations_df.empty:
                relations_str = list(zip(relations_df[relations_df['case:concept:name'] == instances[0].case_concept_name]['source'],
                            relations_df[relations_df['case:concept:name'] == instances[0].case_concept_name]['target']))
            else:
                relations_str = []
            relations = []
            for src_str, dest_str in relations_str:
                src_inst = next((inst for inst in instances if inst.concept_instance == src_str))
                dest_inst = next((inst for inst in instances if inst.concept_instance == dest_str))
                relations.append((src_inst, dest_inst))
            # hierarchical_case.define_relations(relations)
            # hierarchical_case = HierarchicalCase(hinstances=instances, relations=relations, hierarchy_level=hierarchy_level)
            hierarchical_case = HierarchicalCaseFactory.from_hinstances(hinstances=instances, relations=relations, hierarchy_level=hierarchy_level)
            # hierarchical_case.visualize()
        hierarchical_cases.append(hierarchical_case)
    return HierarchicalLogFactory.from_hcases(hcases=hierarchical_cases, hierarchy_level=hierarchy_level)


def construct_instances(instances_df: pd.DataFrame) -> List[HierarchicalInstance]:
    return [
        HierarchicalInstanceFactory.from_attributes(
            case_concept_name=str(row['case:concept:name']),
            concept_instance=str(row['concept:instance']),
            concept_name=str(row['concept:name']),
            hierarchy_level=int(row['hierarchy:level']),
            time_start=pd.to_datetime(row['time:start']),
            time_complete=pd.to_datetime(row['time:complete'])
        )
        for _, row in instances_df.iterrows()
    ]



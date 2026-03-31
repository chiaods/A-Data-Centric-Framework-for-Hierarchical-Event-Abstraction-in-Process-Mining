from src.objects.log.hierarchical_log import HierarchicalLog
from typing import Optional, List, Tuple, Dict
from .context_extraction import base as context_extraction
from .abstraction_class_discovery import base as clustering_on_context
from .abstraction_class_mapping import base as abstraction_class_mapping
from .abstraction_instance_identification import base as abstraction_instance_identification
from . import convert_to_transitive_reduction
from pathlib import Path
from src.objects.log.exporter import exporter as polog_exporter
from bidict import bidict
import json
# from pm4py.objects.log.obj import EventLog
# from pm4py.objects.log.exporter.xes import exporter as xes_exporter


def apply(hlog: HierarchicalLog, export_dirpath: Optional[Path] = None) -> Optional[List[HierarchicalLog]]:
    hlogs = []
    hierarchical_level = 0

    while True:
        print(f"Start Level {hierarchical_level}")
        hlog.hierarchy_level = hierarchical_level

        for hcase in hlog:
            for hinst in hcase:
                if hasattr(hinst, '_abstr_class'):
                    del hinst._abstr_class

        hlog, class_logs = apply_event_abstraction(hlog, export_dirpath / f"Level{str(hierarchical_level)}_mapping")

        if is_maximal_hierarchy_level(hlog):
            print('Reach Maximal')
            break

        print(f"Level {hierarchical_level} is elevated to level {hierarchical_level+1}.")
        hierarchical_level += 1
        hlog.hierarchy_level = hierarchical_level

        if export_dirpath:
            polog_exporter.apply(hlog, str(export_dirpath / f"Level{str(hierarchical_level)}"))
            export_class_logs(class_logs, export_dirpath / f"Level{str(hierarchical_level)}_ClassLogs")
        else:
            hlogs.append(hlog)

    if export_dirpath is None:
        return hlogs


def export_class_logs(class_logs, classlog_dirpath: Path):

    classlog_dirpath.mkdir(exist_ok=True, parents=True)

    class_filename_mapping = bidict({'C' + str(cnt): class_name for cnt, class_name in
                                     enumerate(list(class_logs.keys()), start=1)})

    with open(classlog_dirpath / 'filename_classname_mapping.json', 'w', encoding='utf-8') as f:
        json.dump(dict(class_filename_mapping), f, indent=4)

    for class_name, class_log in class_logs.items():
        polog_exporter.apply(class_log, str(classlog_dirpath / class_filename_mapping.inverse[class_name]))


def is_maximal_hierarchy_level(hlog: Optional[HierarchicalLog]):
    if hlog is None: return True
    if len({hinst.concept_name for hcase in hlog for hinst in hcase}) <= 1: return True
    return False


def apply_event_abstraction(hlog: HierarchicalLog, mapping_path: Optional[Path] = None) -> \
        Tuple[Optional[HierarchicalLog], Optional[Dict[str, HierarchicalLog]]]:
    convert_to_transitive_reduction.apply(hlog)
    contexts = context_extraction.apply(hlog)
    named_abstraction_classes, memberships, distance_dicto = clustering_on_context.apply(contexts)

    if not named_abstraction_classes:
        print('reach maximal')
        return None, None

    abstraction_class_mapping.apply(hlog, named_abstraction_classes, memberships, distance_dicto)

    if mapping_path is not None:
        polog_exporter.apply(hlog, str(mapping_path))


    abstraction_log, class_logs = abstraction_instance_identification.apply(hlog)

    return abstraction_log, class_logs





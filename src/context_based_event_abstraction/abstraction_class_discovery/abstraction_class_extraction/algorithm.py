from src.context_based_event_abstraction.typing import MembershipMatrix, AbstractedClassNames, Memberships, Name2AbstractionClassesMapping, AbstractedClasses
from typing import Optional, Tuple
from . import name_abstracted_classes
from bidict import bidict
from src.core.config import ContextBasedConfig, ClassDrivenConfig, InstanceDrivenConfig
import numpy as np


def apply(membership_matrix: MembershipMatrix, elem2idx_mapping,
          config: Optional[ContextBasedConfig] = None) -> Tuple[Optional[Name2AbstractionClassesMapping], Optional[Memberships]]:
    try:
        config = ContextBasedConfig.instance()
    except:
        config = config

    abstracted_classes = discover_with_threshold(membership_matrix, elem2idx_mapping, config)

    if not abstracted_classes: return None, None

    abstracted_class_names = name_abstracted_classes.apply(abstracted_classes)
    named_abstraction_classes = extract_abstraction_classes(abstracted_classes, abstracted_class_names, elem2idx_mapping, config)

    memberships = transform_memberships(membership_matrix, abstracted_classes, abstracted_class_names, elem2idx_mapping, config)

    if isinstance(config, ClassDrivenConfig):
        return named_abstraction_classes, None

    return named_abstraction_classes, memberships # InstanceDrivenConfig


def discover_with_threshold(membership_matrix: MembershipMatrix, elem2idx_mapping: bidict, config: ContextBasedConfig) -> Optional[AbstractedClasses]:
    # for singleton or empty, replace with None
    membership_matrix = np.array(membership_matrix)
    n_clusters = membership_matrix.shape[1]
    threshold = 1 / n_clusters

    abstraction_classes = []
    for cluster_idx in range(n_clusters):
        # Vectorized row selection
        valid_idx = np.where(membership_matrix[:, cluster_idx] > threshold)[0]
        cluster = {elem2idx_mapping.inverse[idx] for idx in valid_idx}

        if isinstance(config, InstanceDrivenConfig):
            cluster = {hinstance.concept_name for hinstance in cluster}

        abstraction_classes.append(cluster if len(cluster) > 1 else None)

    if not any(abstraction_classes):
        return None

    merge_subset(abstraction_classes)

    return abstraction_classes


def merge_subset(abstraction_classes):
    replacement = {}
    for idx, abstraction_class in enumerate(abstraction_classes):
        if abstraction_class is not None:
            for class_tmp in abstraction_classes:
                if class_tmp is not None and abstraction_class != class_tmp and abstraction_class.issubset(class_tmp):
                    replacement[idx] = class_tmp
    for idx, hact in replacement.items():
        abstraction_classes[idx] = hact


def extract_abstraction_classes(abstracted_classes: AbstractedClasses, abstracted_class_names: AbstractedClassNames,
                                elem2idx_mapping: bidict, config: ContextBasedConfig) -> Name2AbstractionClassesMapping:
    # config = ContextBasedConfig.instance()
    named_abstracted_classes = bidict()

    for i, abstraction_class in enumerate(abstracted_classes):
        if abstraction_class:
            named_abstracted_classes[abstracted_class_names[i]] = frozenset(abstraction_class)

    all_has = set(list(elem2idx_mapping.keys()))
    if isinstance(config, InstanceDrivenConfig):
        all_has = {inst.concept_name for inst in all_has}
    singletons = all_has.difference(set().union(*[ac for ac in abstracted_classes if ac]))
    for singleton in singletons:
        named_abstracted_classes[singleton] = frozenset({singleton})

    return named_abstracted_classes


def transform_memberships(membership_matrix: MembershipMatrix,
                          abstracted_classes: AbstractedClasses,
                          abstracted_class_names: AbstractedClassNames,
                          elem2idx_mapping: bidict,
                          config: ContextBasedConfig) -> Memberships:
    # config = ContextBasedConfig.instance()
    memberships = dict()

    singleton_labels = {list(ac)[0] for ac in abstracted_classes if ac is not None and len(ac) == 1}

    for elemidx, probs in enumerate(membership_matrix):
        elem = elem2idx_mapping.inverse[elemidx]
        elem_label = elem if isinstance(config, ClassDrivenConfig) else elem.concept_name

        if elem_label not in singleton_labels:
            memberships[elem] = [(abstracted_class_names[cluster_id],
                                  abstracted_classes[cluster_id],
                                  prob) for cluster_id, prob in enumerate(probs)]
    return memberships



from src.objects.log.hierarchical_log import HierarchicalLog
from src.objects.log.hierarchical_case import HierarchicalCase
from ..util import is_case_mapping_complete
from scipy.sparse import lil_matrix
import numpy as np
from sklearn.semi_supervised import LabelSpreading
from bidict import bidict
from src.context_based_event_abstraction.abstraction_class_mapping import map_singletons


def apply(hlog: HierarchicalLog, distance_dicto, name2abstractionclass_mapping):
    for hcase in hlog:
        assign_edge_weight(hcase, distance_dicto)

        if not is_case_mapping_complete(hcase):
            apply_to_hcase(hcase, name2abstractionclass_mapping)
            modify_invalid_assignment(hcase, name2abstractionclass_mapping)

    map_singletons.apply(hlog, name2abstractionclass_mapping)


def apply_to_hcase(hcase: HierarchicalCase, name2abstractionclass_mapping):
    hinst_to_idx = bidict({hinst: i for i, hinst in enumerate(hcase.hinstances)})
    acname_to_idx = bidict({acname: i for i, acname in enumerate(name2abstractionclass_mapping.keys())})

    # Convert graph and propagate labels
    similarity_matrix = convert_graph_to_similarity_matrix(hcase, hinst_to_idx)
    predicted_labels = propagate_labels(similarity_matrix, hinst_to_idx, acname_to_idx)

    if predicted_labels is None: return

    for idx, prediction_id in enumerate(predicted_labels):
        hinstance = hinst_to_idx.inverse[idx]
        ac_name = acname_to_idx.inverse[prediction_id]
        hcase.hinstance_map[hinstance.concept_instance]._abstr_class = ac_name


def modify_invalid_assignment(hcase: HierarchicalCase, name2abstractionclass_mapping):
    for hinstance in hcase:

        if not hasattr(hinstance, '_abstr_class'):
            continue

        propagated_label = hinstance._abstr_class
        valid_labels = {acname for acname, ac in name2abstractionclass_mapping.items() if hinstance.concept_name in ac}

        if propagated_label not in valid_labels:
            hinstance._abstr_class = None


def assign_edge_weight(hcase: HierarchicalCase, distance_dicto) -> None:
    for src_inst, tgt_inst in hcase.edges():
        hcase[src_inst][tgt_inst]['similarity'] = 1 - distance_dicto[(src_inst, tgt_inst)]


def convert_graph_to_similarity_matrix(hcase, node_to_idx) -> lil_matrix:
    n_nodes = len(node_to_idx)
    similarity_matrix = lil_matrix((n_nodes, n_nodes))

    # Fill matrix with edge weights
    for src, tgt in hcase.edges():
        i, j = node_to_idx[src], node_to_idx[tgt]
        similarity_matrix[i, j] = similarity_matrix[j, i] = hcase[src][tgt]['similarity'] # Symmetrize

    return similarity_matrix


def propagate_labels(similarity_matrix, hinst_to_idx, acname_to_idx):
    similarity_matrix = similarity_matrix.toarray()

    # Prepare labels
    labels = np.full(len(hinst_to_idx), -1)
    has_labels = False

    for hinst, idx in hinst_to_idx.items():
        assigned = getattr(hinst, "_abstr_class", None)
        if assigned is not None:
            labels[idx] = acname_to_idx[assigned]
            has_labels = True

    if not has_labels:
        return None

    # Initialize and fit model
    model = LabelSpreading(kernel='rbf', gamma=1.0, alpha=0.2, tol=1e-4)
    model.fit(similarity_matrix, labels)

    return model.transduction_
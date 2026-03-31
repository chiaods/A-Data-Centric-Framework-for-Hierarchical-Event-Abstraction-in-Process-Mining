from src.objects.log.hierarchical_log import HierarchicalLog
import pandas as pd
import networkx as nx
from pathlib import Path
from enum import Enum
from typing import Optional, Dict, Any, List, Union, Iterable, Mapping
from pydantic import BaseModel, Field
from datetime import datetime
import json


class RelationType(str, Enum):
    """Defines the types of relation processing available for the hierarchy graph."""
    TRANSITIVE_REDUCTION = "transitive_reduction"
    TRANSITIVE_CLOSURE = "transitive_closure"


class ExportParameters(BaseModel):
    """Configuration parameters for exporting hierarchical logs."""
    relation_type: RelationType = Field(
        default=RelationType.TRANSITIVE_REDUCTION,
        description="Type of relation processing to apply to the hierarchy graph"
    )
    verbose: bool = Field(
        default=True,
        description="Whether to print progress information during export"
    )
    custom_params: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional custom parameters for specialized processing"
    )
    timestamp_format: str = Field(
        default="%Y-%m-%d %H:%M:%S",
        description="Format string for datetime serialization"
    )

    @property
    def description(self) -> str:
        """Returns a human-readable description of the export configuration."""
        desc = f"Export with {self.relation_type.value} relation processing"
        if self.custom_params:
            desc += f" and custom parameters: {json.dumps(self.custom_params)}"
        return desc

from networkx.algorithms.dag import transitive_reduction

def process_relations(graph: nx.DiGraph, processing_type: RelationType) -> nx.DiGraph:
    """
    Apply the specified relation processing to the graph while preserving attributes.

    Args:
        graph: Input directed graph representing the hierarchy relations
        processing_type: Type of relation processing to apply

    Returns:
        Processed graph with all original attributes preserved
    """
    # Preserve all attributes
    node_attrs = {n: graph.nodes[n] for n in graph.nodes()}
    graph_attrs = graph.graph

    processed_graph: nx.DiGraph
    if processing_type == RelationType.TRANSITIVE_REDUCTION:
        try:
            processed_graph = transitive_reduction(graph)
        except:
            print(nx.is_directed(graph))  # True if directed
            print(nx.is_directed_acyclic_graph(graph))  # True if DAG
        processed_graph = transitive_reduction(graph)
    elif processing_type == RelationType.TRANSITIVE_CLOSURE:
        processed_graph = nx.transitive_closure(graph)
    else:
        raise NotImplementedError(f"Unsupported relation processing type: {processing_type.value}")

    # Restore all attributes
    processed_graph.graph.update(graph_attrs)

    for n in processed_graph.nodes():
        processed_graph.nodes[n].update(node_attrs[n])

    return processed_graph


def serialize_value(value: Any, timestamp_format: str) -> Union[str, int, float, bool, List, Dict]:
    """Helper function to serialize various types of values for DataFrame storage."""
    if isinstance(value, (str, int, float, bool)):
        return value
    elif isinstance(value, datetime):
        return value.strftime(timestamp_format)
    elif isinstance(value, Iterable) and not isinstance(value, (str, bytes, Mapping)):
        return [serialize_value(v, timestamp_format) for v in value]
    elif isinstance(value, Mapping):  # Covers dicts and other mapping types
        return {k: serialize_value(v, timestamp_format) for k, v in value.items()}
    elif hasattr(value, 'to_dict'):
        return value.to_dict()
    else:
        return str(value)


def apply(hlog: HierarchicalLog, base_output_file_path: str, parameters: Optional[ExportParameters] = None) -> None:
    """
    Export hierarchical log to parquet files with relation processing.

    Args:
        hlog: HierarchicalLog to export
        base_output_file_path: Base path for output files (will generate _instances.parquet and _relations.parquet)
        parameters: Configuration parameters for export processing
    """
    for hcase in hlog:
        for hinstance in hcase:
            break
        break

    params = parameters if parameters is not None else ExportParameters()
    output_path = Path(base_output_file_path)

    instances = []
    relations = []

    if params.verbose:
        print(f"Starting export with configuration: {params.description}")

    for hierarchical_case in hlog:
        case_graph_reduced = hierarchical_case.to_plain_graph()

        try:
            processed_relations = process_relations(case_graph_reduced, params.relation_type)
        except:
            print(hierarchical_case.concept_name)
            cycle = nx.find_cycle(case_graph_reduced)
            print("Cycle found:")
            for (src, des) in cycle:
                print((src.concept_instance, src.time_complete))
                print((des.concept_instance, des.time_complete))
                print('-'*5)
        processed_relations = process_relations(case_graph_reduced, params.relation_type)
        # Collect instances
        for instance in hierarchical_case:
            instance_data = {
                'case:concept:name': hierarchical_case.concept_name,
                'hierarchy:level': hierarchical_case.hierarchy_level,
                **{k: serialize_value(v, params.timestamp_format) for k, v in instance.to_dict().items()} # ToDo: check mandatory attributes
            }
            if hasattr(instance, '_abstr_class'):
                instance_data.update({'_abstr_class': instance._abstr_class})
            instances.append(instance_data)

        # Collect relations
        for src, tgt in processed_relations.edges():
            relation_dict = {
                'case:concept:name': hierarchical_case.concept_name,
                'hierarchy:level': hierarchical_case.hierarchy_level,
                'source': src.concept_instance,
                'target': tgt.concept_instance,
                **{k: serialize_value(v, params.timestamp_format) for k, v in processed_relations[src][tgt].items()}
            }
            relations.append(relation_dict)

    # Create DataFrames
    instances_df = pd.DataFrame(instances)
    relations_df = pd.DataFrame(relations)

    # print(instances_df.head(5))
    # print(instances_df.columns)

    # Generate output paths
    instances_path = output_path.with_name(f"{'_'.join([output_path.stem, 'instances'])}.parquet")
    relations_path = output_path.with_name(f"{'_'.join([output_path.stem, 'relations'])}.parquet")

    # Export to parquet files
    instances_df.to_parquet(instances_path, index=False) # here is the bug
    relations_df.to_parquet(relations_path, index=False)

    if params.verbose:
        print(f"Export configuration: {params.description}")
        print(f"Hierarchical instances exported to: {instances_path}")
        print(f"Hierarchical relations exported to: {relations_path}")
        print(f"Statistics: {len(instances_df)} instances, {len(relations_df)} relations, {len(hlog)} hcases")

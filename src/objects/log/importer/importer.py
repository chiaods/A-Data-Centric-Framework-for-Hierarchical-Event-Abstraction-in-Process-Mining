import pandas as pd
from pathlib import Path
from typing import Optional, Any, Tuple
from pydantic import BaseModel, Field
from datetime import datetime
from src.objects.log.hierarchical_log import HierarchicalLog
from pm4py.objects.log.importer.xes import importer as xes_importer
import pm4py.convert as pm4py_converter
from src.objects.log.importer import construct_log


class ImportParameters(BaseModel):
    """Configuration parameters for importing hierarchical logs."""
    timestamp_format: str = Field(
        default="%Y-%m-%d %H:%M:%S",
        description="Format string for datetime deserialization"
    )
    verbose: bool = Field(
        default=True,
        description="Whether to print progress information during import"
    )
    hierarchy_level: int = Field(
        default=0,
        description="The level of the hierarchical log being imported. 0 for flat, >0 for hierarchical."
    )


def deserialize_value(value: Any, timestamp_format: str) -> Any:
    """
    Helper function to deserialize various types of values from DataFrame storage.
    This is the inverse of serialize_value.
    """
    if isinstance(value, str):
        try:
            # Attempt to deserialize datetime strings
            return datetime.strptime(value, timestamp_format)
        except ValueError:
            pass # Not a datetime string, return as is
        return value
    elif isinstance(value, (int, float, bool)):
        return value
    elif isinstance(value, list):
        return [deserialize_value(v, timestamp_format) for v in value]
    elif isinstance(value, dict):
        return {k: deserialize_value(v, timestamp_format) for k, v in value.items()}
    else:
        # For any other types, return as is. If custom objects were serialized
        # via to_dict(), you'd need logic here to reconstruct them.
        return value


def apply(instance_file_path: Path, relation_file_path: Optional[Path] = None,
          parameters: Optional[ImportParameters] = None) -> HierarchicalLog:
    """
    Import hierarchical log data from Parquet files and reconstruct the HierarchicalLog object.

    Args:
        instance_file_path: If level = 0, it expects parquet, csv, or xes.
                            Otherwise, only parquet file with `<...>_instances.parquet`
        relation_file_path: If level = 0, it should be None.
                            Otherwise, it expects file named with `<...>_relations.parquet`.
        parameters: Optional configuration parameters for the import process.
                    If None, default `ImportParameters` will be used.

    Returns:
        A reconstructed HierarchicalLog object.
    """
    params = parameters if parameters is not None else ImportParameters()
    # instance_file_path = Path(instance_file_path)
    # relation_file_path = Path(relation_file_path) if relation_file_path else relation_file_path

    if params.verbose:
        print(f"Starting import for level {params.hierarchy_level}...")
        print(f"Instance file: {instance_file_path}")
        if relation_file_path:
            print(f"Relation file: {relation_file_path}")

    instances_df, relations_df = _read_log(instance_file_path, relation_file_path, params)

    if params.verbose:
        print(f"Loaded {len(instances_df)} instances.")
        if relations_df is not None:
            print(f"Loaded {len(relations_df)} relations.")

    # Create and return the HierarchicalLog
    # ToDo: apply transitive reduction
    final_log = construct_log.apply(instances_df, relations_df, parameters.hierarchy_level)
    if params.verbose:
        print(f"Successfully imported {len(final_log)} hierarchical cases.")
        print("Import complete.")

    return final_log


def _read_log_file(file_path: Path) -> pd.DataFrame:
    """Helper to read a single log file (CSV, Parquet, XES)."""
    file_type = file_path.suffix.lstrip('.').lower()

    if file_type == 'csv':
        return pd.read_csv(file_path)
    elif file_type == 'parquet':
        return pd.read_parquet(file_path)
    elif file_type == 'xes':
        xes_log = xes_importer.apply(str(file_path))
        return pm4py_converter.convert_to_dataframe(xes_log)
    else:
        raise ValueError(f"Unsupported input file type: {file_type}")


def _read_log(instance_file_path: Path, relation_file_path: Optional[Path],
              parameters: ImportParameters) -> Tuple[pd.DataFrame, Optional[pd.DataFrame]]:
    """
    Reads the instance and relation dataframes based on the log level and file paths.
    Performs initial file existence and basic column checks.
    """

    instances_df = _read_log_file(instance_file_path)

    required_instance_columns = {'case:concept:name', 'concept:name', 'hierarchy:level', 'time:start', 'time:complete', 'concept:instance'}
    required_relation_columns = {'case:concept:name', 'hierarchy:level', 'source', 'target'}
    if not required_instance_columns.issubset(set(instances_df.columns)):
        raise ValueError(f"Missing required columns {required_instance_columns.difference(set(instances_df.columns))}.")

    if parameters.hierarchy_level == 0:
        if relation_file_path is not None:
            raise ValueError(f"For level 0, the relation are constructed by timestamps."
                             f"Remove {relation_file_path} from input.")
        return instances_df, None

    elif parameters.hierarchy_level > 0:
        if relation_file_path is None:
            raise ValueError(f"For level > 0, 'relation_file_path' must be provided.")

        relations_df = pd.read_parquet(relation_file_path)

        if not relations_df.empty and not required_relation_columns.issubset(set(relations_df.columns)):
            raise ValueError(
                f"Missing required columns {required_relation_columns.difference(set(relations_df.columns))}.")
        if not relations_df.empty:
            _check_attribute_consistency(instances_df, relations_df, parameters)
        return instances_df, relations_df

    else:
        raise ValueError(f"Invalid hierarchical level: {parameters.level}. Must be 0 or greater.")


def _check_attribute_consistency(instances_df: pd.DataFrame, relations_df: pd.DataFrame, parameters: ImportParameters):
    instance_levels = set(instances_df['hierarchy:level'].unique())
    relation_levels = set(relations_df['hierarchy:level'].unique())

    if len(instance_levels) != 1 or instance_levels != relation_levels or {parameters.hierarchy_level} != instance_levels:
        raise ValueError("Level attribute is not unique or not consistent.")

    instance_case_names = set(instances_df['case:concept:name'].unique())
    relation_case_names = set(relations_df['case:concept:name'].unique())

    # Check if all case names in relations_df are present in instances_df
    missing_instances = relation_case_names.difference(instance_case_names)
    if len(missing_instances) > 0:
        raise ValueError(
            f"The instances with cases {list(missing_instances)} are present in relations_df but not provided in instances_df.")





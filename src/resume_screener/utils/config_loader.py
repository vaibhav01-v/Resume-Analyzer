"""YAML configuration loader and validation utilities."""

from pathlib import Path
from typing import Any, Dict, Union

import yaml


def load_yaml_config(config_path: Union[str, Path] = "configs/config.yaml") -> Dict[str, Any]:
    """Load and parse a YAML configuration file.

    Args:
        config_path: File system path to the YAML file.

    Returns:
        Nested dictionary of configuration parameters.

    Raises:
        FileNotFoundError: If the configuration file cannot be found.
        ValueError: If the file contents cannot be parsed as valid YAML.
    """
    path = Path(config_path)
    if not path.is_file():
        raise FileNotFoundError(f"Configuration file not found at: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return data or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"Error parsing YAML file {path}: {exc}") from exc

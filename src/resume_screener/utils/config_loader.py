"""YAML configuration loader and validation utilities."""

from pathlib import Path
from typing import Any, Dict, Union


def load_yaml_config(config_path: Union[str, Path] = "configs/config.yaml") -> Dict[str, Any]:
    """Load and parse YAML configuration file.

    Args:
        config_path: File system path to the YAML configuration file.

    Returns:
        Nested dictionary of configuration parameters.

    Raises:
        FileNotFoundError: If the configuration file cannot be found.
        ValueError: If the file contents cannot be parsed as valid YAML.
    """
    pass


import json
import pytest

from src.config_manager import (
    ConfigManager,
    ConfigurationError,
    DEFAULT_CONFIG,
)


def test_valid_configuration_loads():
    manager = ConfigManager()
    assert manager.get("project", "library_name") == "sample_stdcell"


def test_project_version_is_available():
    manager = ConfigManager()
    assert manager.get("project", "framework_version") == "2.0.0"


def test_input_paths_resolve():
    manager = ConfigManager()

    assert manager.resolve_path("verilog").is_absolute()
    assert manager.resolve_path("liberty").is_absolute()
    assert manager.resolve_path("lef").is_absolute()


def test_missing_configuration_file():
    with pytest.raises(ConfigurationError):
        ConfigManager(DEFAULT_CONFIG.parent / "missing.json")


def test_invalid_json(tmp_path):
    config_file = tmp_path / "invalid.json"
    config_file.write_text("{invalid json")

    with pytest.raises(ConfigurationError):
        ConfigManager(config_file)


def test_missing_required_section(tmp_path):
    config = json.loads(DEFAULT_CONFIG.read_text())
    del config["policy"]

    config_file = tmp_path / "missing_section.json"
    config_file.write_text(json.dumps(config))

    with pytest.raises(ConfigurationError):
        ConfigManager(config_file)


def test_invalid_validation_switch(tmp_path):
    config = json.loads(DEFAULT_CONFIG.read_text())
    config["validation"]["area"] = "enabled"

    config_file = tmp_path / "invalid_switch.json"
    config_file.write_text(json.dumps(config))

    with pytest.raises(ConfigurationError):
        ConfigManager(config_file)


def test_invalid_policy_value(tmp_path):
    config = json.loads(DEFAULT_CONFIG.read_text())
    config["policy"]["strict_mode"] = "yes"

    config_file = tmp_path / "invalid_policy.json"
    config_file.write_text(json.dumps(config))

    with pytest.raises(ConfigurationError):
        ConfigManager(config_file)

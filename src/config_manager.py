
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "library_config.json"

REQUIRED_SECTIONS = (
    "project",
    "inputs",
    "validation",
    "policy",
    "reporting",
    "severity",
)

REQUIRED_INPUTS = ("verilog", "liberty", "lef", "gds")


class ConfigurationError(Exception):
    """Raised when framework configuration is invalid."""


class ConfigManager:

    def __init__(self, config_path=DEFAULT_CONFIG):
        self.config_path = Path(config_path).resolve()
        self.config = self._load_config()

    def _load_config(self):
        if not self.config_path.is_file():
            raise ConfigurationError(
                f"Configuration file not found: {self.config_path}"
            )

        try:
            with self.config_path.open("r", encoding="utf-8") as file:
                config = json.load(file)
        except json.JSONDecodeError as error:
            raise ConfigurationError(
                f"Invalid JSON at line {error.lineno}, "
                f"column {error.colno}: {error.msg}"
            ) from error

        if not isinstance(config, dict):
            raise ConfigurationError(
                "Configuration root must be a JSON object"
            )

        self._validate_structure(config)
        return config

    def _validate_structure(self, config):
        missing_sections = [
            section for section in REQUIRED_SECTIONS
            if section not in config
        ]

        if missing_sections:
            raise ConfigurationError(
                f"Missing configuration sections: {missing_sections}"
            )

        for section in REQUIRED_SECTIONS:
            if not isinstance(config[section], dict):
                raise ConfigurationError(
                    f"Section '{section}' must be an object"
                )

        missing_inputs = [
            name for name in REQUIRED_INPUTS
            if name not in config["inputs"]
        ]

        if missing_inputs:
            raise ConfigurationError(
                f"Missing input definitions: {missing_inputs}"
            )

        for name, value in config["inputs"].items():
            if not isinstance(value, str) or not value.strip():
                raise ConfigurationError(
                    f"Input path '{name}' must be a non-empty string"
                )

        if not isinstance(config["validation"], dict):
            raise ConfigurationError("Invalid validation configuration")

        for name, enabled in config["validation"].items():
            if not isinstance(enabled, bool):
                raise ConfigurationError(
                    f"Validation switch '{name}' must be true or false"
                )

        for key in ("fail_on_error", "fail_on_warning", "strict_mode"):
            if not isinstance(config["policy"].get(key), bool):
                raise ConfigurationError(
                    f"Policy '{key}' must be true or false"
                )

    def get(self, section, key, default=None):
        return self.config.get(section, {}).get(key, default)

    def resolve_path(self, input_name):
        inputs = self.config["inputs"]

        if input_name not in inputs:
            raise ConfigurationError(
                f"Unknown input definition: {input_name}"
            )

        path = Path(inputs[input_name])

        if not path.is_absolute():
            path = PROJECT_ROOT / path

        return path.resolve()

    def validate_inputs(self, enabled_only=True):
        missing = []

        for name in REQUIRED_INPUTS:
            if enabled_only and name == "gds":
                if not self.get("validation", "gds_validation", False):
                    continue

            path = self.resolve_path(name)

            if not path.is_file():
                missing.append((name, str(path)))

        return missing


if __name__ == "__main__":
    try:
        manager = ConfigManager()

        print("CONFIGURATION LOAD: PASS")
        print("Project:", manager.get("project", "name"))
        print("Library:", manager.get("project", "library_name"))
        print("Framework version:",
              manager.get("project", "framework_version"))

        print("\nINPUT PATHS:")
        for name in REQUIRED_INPUTS:
            print(f"{name}: {manager.resolve_path(name)}")

        print("\nINPUT VALIDATION:")
        missing = manager.validate_inputs()

        if missing:
            for name, path in missing:
                print(f"ERROR: Missing {name}: {path}")
            raise SystemExit(1)

        print("All enabled input files exist.")

    except ConfigurationError as error:
        print(f"CONFIGURATION ERROR: {error}")
        raise SystemExit(1)

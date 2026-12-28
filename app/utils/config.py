"""Application settings loaded from TOML, environment variables, and .env."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import dotenv_values


class ConfigError(ValueError):
    """Raised when required application configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    """Validated application settings; credentials are excluded from repr."""

    gemini_api_key: str = field(repr=False)
    elevenlabs_api_key: str = field(repr=False)
    llm_provider: str
    llm_model_id: str
    request_timeout_seconds: float
    retry_count: int
    max_recording_length_seconds: int
    history_length: int
    log_level: str


def _section(settings_data: dict[str, Any], name: str) -> dict[str, Any]:
    value = settings_data.get(name)
    if not isinstance(value, dict):
        raise ConfigError(
            f"Settings file is missing the [{name}] section or it is invalid."
        )
    return value


def _required_value(section: dict[str, Any], name: str, section_name: str) -> Any:
    if name not in section:
        raise ConfigError(
            f"Settings file is missing '{name}' in the [{section_name}] section."
        )
    return section[name]


def _read_positive_number(value: Any, setting: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ConfigError(f"'{setting}' must be a number greater than zero.")
    return float(value)


def _read_non_negative_integer(value: Any, setting: str) -> int:
    if type(value) is not int or value < 0:
        raise ConfigError(f"'{setting}' must be a non-negative integer.")
    return value


def _read_positive_integer(value: Any, setting: str) -> int:
    if type(value) is not int or value <= 0:
        raise ConfigError(f"'{setting}' must be a positive integer.")
    return value


def load_settings(
    settings_path: Path | None = None,
    env_path: Path | None = None,
) -> Settings:
    """Load and validate settings; process environment values override .env."""
    project_root = Path(__file__).resolve().parents[2]
    settings_file = settings_path or project_root / "config" / "settings.toml"
    dotenv_file = env_path or project_root / ".env"

    if not settings_file.is_file():
        raise ConfigError(
            f"Settings file not found: {settings_file}. "
            "Create config/settings.toml from the project template."
        )

    try:
        with settings_file.open("rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"Settings file has invalid TOML: {settings_file}.") from error
    except OSError as error:
        raise ConfigError(f"Cannot read settings file: {settings_file}.") from error

    dotenv_data = dotenv_values(dotenv_path=dotenv_file, encoding="utf-8")

    def get_secret(*names: str) -> str:
        for name in names:
            value = os.environ.get(name) or dotenv_data.get(name)
            if value and value.strip():
                return value.strip()
        names_text = " or ".join(names)
        raise ConfigError(
            f"Missing required API key ({names_text}). "
            f"Set it in {dotenv_file} or as an environment variable."
        )

    llm = _section(data, "llm")
    timeouts = _section(data, "timeouts")
    recording = _section(data, "recording")
    memory = _section(data, "memory")
    logging_settings = _section(data, "logging")

    provider = _required_value(llm, "provider", "llm")
    if provider != "google":
        raise ConfigError("'llm.provider' must be 'google'.")

    model_id = _required_value(llm, "model_id", "llm")
    if not isinstance(model_id, str) or not model_id.strip():
        raise ConfigError("'llm.model_id' must be a non-empty string.")

    log_level = _required_value(logging_settings, "level", "logging")
    if not isinstance(log_level, str) or log_level.upper() not in {
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    }:
        raise ConfigError(
            "'logging.level' must be DEBUG, INFO, WARNING, ERROR, or CRITICAL."
        )

    return Settings(
        gemini_api_key=get_secret("GEMINI_API_KEY", "GOOGLE_API_KEY", "LLM_API_KEY"),
        elevenlabs_api_key=get_secret("ELEVENLABS_API_KEY"),
        llm_provider=provider,
        llm_model_id=model_id.strip(),
        request_timeout_seconds=_read_positive_number(
            _required_value(timeouts, "request_timeout_seconds", "timeouts"),
            "timeouts.request_timeout_seconds",
        ),
        retry_count=_read_non_negative_integer(
            _required_value(timeouts, "retry_count", "timeouts"),
            "timeouts.retry_count",
        ),
        max_recording_length_seconds=_read_positive_integer(
            _required_value(
                recording, "max_recording_length_seconds", "recording"
            ),
            "recording.max_recording_length_seconds",
        ),
        history_length=_read_positive_integer(
            _required_value(memory, "history_length", "memory"),
            "memory.history_length",
        ),
        log_level=log_level.upper(),
    )

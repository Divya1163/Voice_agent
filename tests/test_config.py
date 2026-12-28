"""Tests for required configuration and secret handling."""

from pathlib import Path

import pytest

from app.utils.config import ConfigError, load_settings

VALID_SETTINGS = """\
[llm]
provider = "google"
model_id = "gemini-3.5-flash-lite"

[timeouts]
request_timeout_seconds = 12
retry_count = 1

[recording]
max_recording_length_seconds = 90

[memory]
history_length = 8

[logging]
level = "INFO"
"""


def _write_config(directory: Path, env_text: str = "") -> tuple[Path, Path]:
    settings_path = directory / "settings.toml"
    env_path = directory / ".env"
    settings_path.write_text(VALID_SETTINGS, encoding="utf-8")
    env_path.write_text(env_text, encoding="utf-8")
    return settings_path, env_path


def test_load_settings_reads_dotenv_and_toml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Load provider keys and runtime limits from the expected sources."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    settings_path, env_path = _write_config(
        tmp_path,
        "GEMINI_API_KEY=gemini-test-key\n"
        "ELEVENLABS_API_KEY=eleven-test-key\n",
    )

    settings = load_settings(settings_path, env_path)

    assert settings.llm_model_id == "gemini-3.5-flash-lite"
    assert settings.request_timeout_seconds == 12
    assert settings.retry_count == 1
    assert settings.max_recording_length_seconds == 90
    assert settings.history_length == 8
    assert "gemini-test-key" not in repr(settings)
    assert "eleven-test-key" not in repr(settings)


def test_process_environment_overrides_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Prefer process-level credentials over local dotenv values."""
    settings_path, env_path = _write_config(
        tmp_path,
        "GEMINI_API_KEY=dotenv-key\nELEVENLABS_API_KEY=dotenv-key\n",
    )
    monkeypatch.setenv("GEMINI_API_KEY", "environment-key")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "environment-key")

    settings = load_settings(settings_path, env_path)

    assert settings.gemini_api_key == "environment-key"
    assert settings.elevenlabs_api_key == "environment-key"


def test_missing_api_key_has_actionable_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Report the missing variable without printing a credential value."""
    for name in (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "LLM_API_KEY",
        "ELEVENLABS_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)
    settings_path, env_path = _write_config(tmp_path)

    with pytest.raises(ConfigError, match="GEMINI_API_KEY"):
        load_settings(settings_path, env_path)


def test_missing_settings_file_has_clear_error(tmp_path: Path) -> None:
    """Report a missing settings file with its expected path."""
    with pytest.raises(ConfigError, match="Settings file not found"):
        load_settings(tmp_path / "missing.toml", tmp_path / ".env")


def test_invalid_limit_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reject invalid configuration values before application startup."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    settings_path, env_path = _write_config(tmp_path)
    settings_path.write_text(
        VALID_SETTINGS.replace("history_length = 8", "history_length = 0"),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="history_length"):
        load_settings(settings_path, env_path)

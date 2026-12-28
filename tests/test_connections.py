"""Tests for provider connection checks using a fake HTTP transport."""

import json
import logging
from collections.abc import Mapping

import pytest

from app.services.connections import (
    ElevenLabsConnectionChecker,
    GeminiConnectionChecker,
    HttpResponse,
    ProviderConnectionError,
)
from app.utils.config import Settings
from scripts.check_connections import run_connection_checks


def _settings(retry_count: int = 0) -> Settings:
    return Settings(
        gemini_api_key="gemini-secret",
        elevenlabs_api_key="eleven-secret",
        llm_provider="google",
        llm_model_id="gemini-3.5-flash-lite",
        request_timeout_seconds=3,
        retry_count=retry_count,
        max_recording_length_seconds=120,
        history_length=10,
        log_level="INFO",
    )


class FakeTransport:
    """Return queued responses and capture requests without network access."""

    def __init__(self, *responses: HttpResponse | Exception) -> None:
        self.responses = list(responses)
        self.requests: list[tuple[str, Mapping[str, str], float]] = []

    def get(
        self, url: str, headers: Mapping[str, str], timeout: float
    ) -> HttpResponse:
        """Return the next fake response or raise its queued exception."""
        self.requests.append((url, headers, timeout))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class FakeChecker:
    """Provide an in-memory implementation of the provider checker interface."""

    provider_name = "fake provider"

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    def check(self) -> None:
        """Succeed or raise a safe, fixed error for the CLI runner test."""
        if self.should_fail:
            raise ProviderConnectionError("fake provider check failed")


def test_gemini_checker_uses_configured_model_and_api_key_header() -> None:
    """Check Gemini metadata using the configured ID and header authentication."""
    response_body = json.dumps(
        {"name": "models/gemini-3.5-flash-lite"}
    ).encode()
    transport = FakeTransport(HttpResponse(200, response_body))
    checker = GeminiConnectionChecker(_settings(), transport)

    checker.check()

    url, headers, timeout = transport.requests[0]
    assert url.endswith("/models/gemini-3.5-flash-lite")
    assert headers["x-goog-api-key"] == "gemini-secret"
    assert "gemini-secret" not in url
    assert timeout == 3


def test_gemini_checker_rejects_mismatched_metadata() -> None:
    """Do not treat metadata for a different model as a successful check."""
    transport = FakeTransport(
        HttpResponse(200, b'{"name":"models/another-model"}')
    )

    with pytest.raises(ProviderConnectionError, match="unexpected model"):
        GeminiConnectionChecker(_settings(), transport).check()


def test_elevenlabs_checker_uses_user_info_endpoint_and_auth_header() -> None:
    """Check ElevenLabs access without logging or parsing profile data."""
    transport = FakeTransport(HttpResponse(200, b'{"email":"private@example.com"}'))
    checker = ElevenLabsConnectionChecker(_settings(), transport)

    checker.check()

    url, headers, timeout = transport.requests[0]
    assert url == "https://api.elevenlabs.io/v1/user"
    assert headers["xi-api-key"] == "eleven-secret"
    assert timeout == 3


def test_transient_server_error_retries_once() -> None:
    """Use the configured retry count for transient provider errors."""
    transport = FakeTransport(
        HttpResponse(503, b"private response"),
        HttpResponse(200, b"{}"),
    )

    ElevenLabsConnectionChecker(_settings(retry_count=1), transport).check()

    assert len(transport.requests) == 2


def test_failure_logs_never_include_credentials_or_response_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Keep keys and response content out of provider error logs."""
    private_text = "synthetic transcript must not be logged"
    transport = FakeTransport(HttpResponse(403, private_text.encode()))
    checker = ElevenLabsConnectionChecker(_settings(), transport)

    with caplog.at_level(logging.WARNING), pytest.raises(ProviderConnectionError):
        checker.check()

    assert "eleven-secret" not in caplog.text
    assert private_text not in caplog.text


def test_connection_runner_accepts_fake_provider_implementations(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Run success and failure fakes through the provider interface."""
    with caplog.at_level(logging.INFO):
        exit_code = run_connection_checks(
            [FakeChecker(), FakeChecker(should_fail=True)]
        )

    assert exit_code == 1
    assert "fake provider: OK" in caplog.text
    assert "fake provider: FAILED" in caplog.text

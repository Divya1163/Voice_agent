"""Provider-agnostic connectivity checks for external API services."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.utils.config import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HttpResponse:
    """Small HTTP response value used by provider checks."""

    status_code: int
    body: bytes


class HttpTransport(Protocol):
    """Interface for issuing provider HTTP requests."""

    def get(
        self, url: str, headers: Mapping[str, str], timeout: float
    ) -> HttpResponse:
        """Perform a GET request and return its status and body."""


class ProviderConnectionChecker(Protocol):
    """Common interface implemented by external provider checks."""

    @property
    def provider_name(self) -> str:
        """Return a non-secret display name for the provider."""

    def check(self) -> None:
        """Raise ProviderConnectionError if this provider check fails."""


class ProviderConnectionError(RuntimeError):
    """Raised when a provider cannot be reached or rejects the check."""


class UrllibTransport:
    """HTTP transport based on Python's standard-library urllib."""

    def get(
        self, url: str, headers: Mapping[str, str], timeout: float
    ) -> HttpResponse:
        """Perform a GET request without exposing response bodies in logs."""
        request = Request(url, headers=dict(headers), method="GET")
        try:
            with urlopen(request, timeout=timeout) as response:
                return HttpResponse(
                    status_code=response.status,
                    body=response.read(),
                )
        except HTTPError as error:
            return HttpResponse(status_code=error.code, body=b"")


class _ApiConnectionChecker:
    """Shared retry and status handling for API metadata checks."""

    provider_name: str
    url: str
    headers: Mapping[str, str]

    def __init__(
        self,
        transport: HttpTransport,
        timeout_seconds: float,
        retry_count: int,
    ) -> None:
        self._transport = transport
        self._timeout_seconds = timeout_seconds
        self._retry_count = retry_count

    def _request(self) -> HttpResponse:
        """Request provider metadata with retries, without logging response data."""
        for attempt in range(self._retry_count + 1):
            try:
                response = self._transport.get(
                    self.url,
                    self.headers,
                    self._timeout_seconds,
                )
            except OSError as error:
                if attempt < self._retry_count:
                    time.sleep(min(0.25 * (2**attempt), 2.0))
                    continue
                logger.warning(
                    "%s connection failed after retries (%s).",
                    self.provider_name,
                    type(error).__name__,
                )
                raise ProviderConnectionError(
                    f"{self.provider_name} connection failed after "
                    f"{attempt + 1} attempt(s) ({type(error).__name__})."
                ) from None

            if 200 <= response.status_code < 300:
                return response

            retryable = (
                response.status_code in {408, 429}
                or response.status_code >= 500
            )
            if retryable and attempt < self._retry_count:
                time.sleep(min(0.25 * (2**attempt), 2.0))
                continue

            logger.warning(
                "%s connection check returned HTTP %d.",
                self.provider_name,
                response.status_code,
            )
            raise ProviderConnectionError(
                f"{self.provider_name} connection check returned "
                f"HTTP {response.status_code}."
            )
        raise ProviderConnectionError(
            f"{self.provider_name} connection check did not complete."
        )

    def check(self) -> None:
        """Check the provider endpoint without logging credentials or payloads."""
        self._request()
        logger.info("%s connection check succeeded.", self.provider_name)


class GeminiConnectionChecker(_ApiConnectionChecker):
    """Check Gemini API access to the configured model using its metadata API."""

    provider_name = "Google Gemini"

    def __init__(
        self,
        settings: Settings,
        transport: HttpTransport,
    ) -> None:
        self._expected_model_name = f"models/{settings.llm_model_id}"
        model_id = quote(settings.llm_model_id, safe="")
        self.url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_id}"
        )
        self.headers = {
            "Accept": "application/json",
            "x-goog-api-key": settings.gemini_api_key,
        }
        super().__init__(
            transport,
            settings.request_timeout_seconds,
            settings.retry_count,
        )

    def check(self) -> None:
        """Check the configured Gemini model and validate its returned ID."""
        response = self._request()
        try:
            model_data = json.loads(response.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ProviderConnectionError(
                "Google Gemini returned invalid model metadata."
            ) from None
        if (
            not isinstance(model_data, dict)
            or model_data.get("name") != self._expected_model_name
        ):
            raise ProviderConnectionError(
                "Google Gemini returned metadata for an unexpected model."
            )
        logger.info("%s connection check succeeded.", self.provider_name)


class ElevenLabsConnectionChecker(_ApiConnectionChecker):
    """Check ElevenLabs API access using its user-info endpoint."""

    provider_name = "ElevenLabs"
    url = "https://api.elevenlabs.io/v1/user"

    def __init__(
        self,
        settings: Settings,
        transport: HttpTransport,
    ) -> None:
        self.headers = {
            "Accept": "application/json",
            "xi-api-key": settings.elevenlabs_api_key,
        }
        super().__init__(
            transport,
            settings.request_timeout_seconds,
            settings.retry_count,
        )

"""Check configured Gemini and ElevenLabs credentials using metadata requests."""

from __future__ import annotations

import logging
import sys
from collections.abc import Sequence

from app.services.connections import (
    ElevenLabsConnectionChecker,
    GeminiConnectionChecker,
    ProviderConnectionChecker,
    ProviderConnectionError,
    UrllibTransport,
)
from app.utils.config import ConfigError, Settings, load_settings
from app.utils.logging_config import configure_logging

logger = logging.getLogger(__name__)


def build_connection_checkers(
    settings: Settings,
) -> tuple[ProviderConnectionChecker, ...]:
    """Build provider checkers sharing one standard-library HTTP transport."""
    transport = UrllibTransport()
    return (
        GeminiConnectionChecker(settings, transport),
        ElevenLabsConnectionChecker(settings, transport),
    )


def run_connection_checks(
    checkers: Sequence[ProviderConnectionChecker],
) -> int:
    """Run provider checks and return a process status without logging payloads."""
    failed = False
    for checker in checkers:
        try:
            checker.check()
            logger.info("%s: OK", checker.provider_name)
        except ProviderConnectionError as error:
            logger.error("%s: FAILED - %s", checker.provider_name, error)
            failed = True
    return 1 if failed else 0


def main() -> int:
    """Load configuration and check both external provider connections."""
    try:
        settings = load_settings()
    except ConfigError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 2

    configure_logging(settings.log_level)
    return run_connection_checks(build_connection_checkers(settings))


if __name__ == "__main__":
    raise SystemExit(main())

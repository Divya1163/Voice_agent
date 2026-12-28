"""Privacy-conscious application logging configuration."""

import logging


def configure_logging(level: str = "INFO") -> None:
    """Configure application logs without logging request or user content."""
    normalized_level = level.upper()
    numeric_level = logging.getLevelNamesMapping().get(normalized_level)
    if numeric_level is None:
        raise ValueError(
            "Logging level must be DEBUG, INFO, WARNING, ERROR, or CRITICAL."
        )
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

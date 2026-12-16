"""Application bootstrap entry point for local startup checks."""

import logging

from architectmind.config import get_settings
from architectmind.shared.logging import configure_logging


def main() -> None:
    """Load settings and initialize logging; the MCP server arrives in Milestone 2."""

    settings = get_settings()
    configure_logging(settings.log_level)
    logging.getLogger(__name__).info(
        "ArchitectMind foundation initialized",
        extra={"environment": settings.environment},
    )


if __name__ == "__main__":
    main()

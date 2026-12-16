"""Application exception types safe for translation at protocol boundaries."""


class ArchitectMindError(Exception):
    """Base class for expected application errors."""


class ConfigurationError(ArchitectMindError):
    """Raised when required application configuration is invalid or absent."""


class ResourceNotFoundError(ArchitectMindError):
    """Raised when a requested application resource does not exist."""

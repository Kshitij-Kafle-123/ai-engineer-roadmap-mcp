import logging

from architectmind.shared.logging import JsonLogFormatter


def test_formatter_redacts_bearer_and_secret_values() -> None:
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Authorization: Bearer supersecret-token api_key=abc123456789",
        args=(),
        exc_info=None,
    )

    formatted = JsonLogFormatter().format(record)

    assert "supersecret-token" not in formatted
    assert "abc123456789" not in formatted
    assert "[REDACTED]" in formatted

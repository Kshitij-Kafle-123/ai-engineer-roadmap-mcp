from architectmind.config import Settings


def test_settings_have_safe_development_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.environment == "development"
    assert settings.log_level == "INFO"


def test_settings_reject_invalid_log_level() -> None:
    try:
        Settings(log_level="TRACE", _env_file=None)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid log level should fail validation")


def test_secret_settings_do_not_leak_through_repr() -> None:
    settings = Settings(bearer_token="s" * 32, _env_file=None)

    assert "s" * 32 not in repr(settings)
    assert settings.bearer_token.get_secret_value() == "s" * 32

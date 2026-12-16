"""Production configuration validation tests."""

from __future__ import annotations

import pytest
from alembic.config import Config
from pydantic import ValidationError

from app.core.config.settings import Settings


_FERNET_KEY = "3rF9wZ2mQvT8xN1pL6yB4cJ0hK7sD5aE2gU9iO3nM8Y="


def _production_settings(**overrides: str | bool) -> dict[str, str | bool]:
    values: dict[str, str | bool] = {
        "app_env": "production",
        "debug": False,
        "jwt_secret_key": "T3st-only-JWT-secret-9f4c2a7e6b1d8x5q0m3n7p2r6s4v9z1",
        "credentials_encryption_key": _FERNET_KEY,
        "database_url": "postgresql://user:password@example.test:5432/sentinelai",
        "cors_origins": "https://sentinelai.example",
    }
    values.update(overrides)
    return values


def test_production_configuration_normalizes_postgresql_url() -> None:
    settings = Settings(**_production_settings())

    assert settings.database_url == "postgresql+psycopg://user:password@example.test:5432/sentinelai"
    assert settings.debug is False
    assert settings.cors_origins_list == ["https://sentinelai.example"]


@pytest.mark.parametrize(
    ("database_url", "expected"),
    [
        (
            "postgres://user:password@example.test:5432/sentinelai",
            "postgresql+psycopg://user:password@example.test:5432/sentinelai",
        ),
        (
            "postgresql://user:password@example.test:5432/sentinelai",
            "postgresql+psycopg://user:password@example.test:5432/sentinelai",
        ),
        (
            "postgresql+psycopg://user:password@example.test:5432/sentinelai",
            "postgresql+psycopg://user:password@example.test:5432/sentinelai",
        ),
    ],
)
def test_supported_postgresql_url_forms_are_normalized(database_url: str, expected: str) -> None:
    settings = Settings(**_production_settings(database_url=database_url))

    assert settings.database_url == expected


def test_url_encoded_credentials_survive_normalization_and_alembic_configuration() -> None:
    database_url = "postgres://user%40name:p%40ss%3Aword@example.test:5432/sentinelai"
    settings = Settings(**_production_settings(database_url=database_url))

    config = Config()
    config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

    assert settings.database_url == "postgresql+psycopg://user%40name:p%40ss%3Aword@example.test:5432/sentinelai"
    assert config.get_main_option("sqlalchemy.url") == settings.database_url


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("debug", True),
        ("jwt_secret_key", "test-secret-key-not-for-production-use-only"),
        ("credentials_encryption_key", "change-me-fernet-key"),
        ("cors_origins", "http://localhost:5173"),
        ("database_url", "sqlite:///./sentinelai.db"),
    ],
)
def test_production_rejects_unsafe_configuration(field: str, value: str | bool) -> None:
    with pytest.raises(ValidationError):
        Settings(**_production_settings(**{field: value}))


@pytest.mark.parametrize(
    "database_url",
    ["", "://invalid", "not a database URL"],
)
def test_invalid_database_urls_are_rejected(database_url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**_production_settings(database_url=database_url))


@pytest.mark.parametrize("database_url", ["postgresql+psycopg2://user:password@host/db", "sqlite:///./sentinelai.db"])
def test_production_rejects_unsupported_database_drivers(database_url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**_production_settings(database_url=database_url))


@pytest.mark.parametrize("cors_origins", ["*", "https://", "not-an-origin", "http://localhost:5173"])
def test_production_rejects_wildcard_and_malformed_cors_origins(cors_origins: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**_production_settings(cors_origins=cors_origins))


@pytest.mark.parametrize(
    "cors_origins",
    [
        "https://*.example",
        "https://example.*",
        "https://user:password@example.test",
        "https://@example.test",
        "https://example.test?mode=1",
        "https://example.test?",
        "https://example.test#section",
        "https://example.test#",
        " https://example.test",
        "https://example.test ",
        "https://exa mple.test",
        "https://example.test, https://other.test",
        "https://example.test,",
        "https://bad_host.test",
        "https://-bad.test",
        "https://bad..test",
        "https://999.999.999.999",
        "https://[192.0.2.1]",
        "https://example.test:abc",
        "https://example.test:",
        "https://example.test:0",
        "https://example.test:65536",
        "https://[2001:db8:::1]",
    ],
)
def test_production_rejects_unsafe_cors_origins(cors_origins: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**_production_settings(cors_origins=cors_origins))


@pytest.mark.parametrize(
    "cors_origins",
    [
        "https://sentinelai.example:8443",
        "https://sentinelai.example:443/",
        "https://[2001:db8::1]:9443",
    ],
)
def test_production_accepts_valid_https_origins_and_ports(cors_origins: str) -> None:
    settings = Settings(**_production_settings(cors_origins=cors_origins))

    assert settings.cors_origins_list == [cors_origins]


@pytest.mark.parametrize("jwt_secret_key", ["a" * 64, "abcd" * 16, "password", "secret-key"])
def test_production_rejects_weak_or_predictable_jwt_secrets(jwt_secret_key: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**_production_settings(jwt_secret_key=jwt_secret_key))


def test_development_sqlite_configuration_remains_supported() -> None:
    settings = Settings(
        app_env="development",
        debug=True,
        jwt_secret_key="test-secret-key-not-for-production-use-only",
        credentials_encryption_key=_FERNET_KEY,
        database_url="sqlite://",
    )

    assert settings.database_url == "sqlite://"


def test_test_sqlite_configuration_remains_supported() -> None:
    settings = Settings(
        app_env="test",
        debug=True,
        jwt_secret_key="test-secret-key-not-for-production-use-only",
        credentials_encryption_key=_FERNET_KEY,
        database_url="sqlite://",
    )

    assert settings.database_url == "sqlite://"

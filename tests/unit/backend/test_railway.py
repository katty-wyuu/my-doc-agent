import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "railway_runtime", Path(__file__).resolve().parents[3] / "deploy/railway/runtime.py"
)
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+asyncpg"])
def test_database_url_preserves_credentials(scheme):
    assert runtime.database_url(
        f"{scheme}://user:fake%40password@postgres.railway.internal:5432/db"
    ) == ("postgresql+asyncpg://user:fake%40password@postgres.railway.internal:5432/db")


def configuration():
    return {
        "DATABASE_URL": "postgresql://user:fake@postgres:5432/db",
        "APP_ORIGIN": "https://example.up.railway.app",
        "RAILWAY_VOLUME_MOUNT_PATH": "/app/persistent",
    }


def test_secure_configuration():
    result = runtime.validate(configuration())
    assert result["SECURE_COOKIES"] == "true"
    assert result["AI_KEY_FILE"] == "/app/persistent/ai.key"
    assert result["UPLOAD_DIR"] == "/app/persistent/uploads"


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "http://example.com",
        "https://example.com/",
        "https://user:fake@example.com",
        "https://example.com/path",
        "https://example.com?query",
        "https://example.com:8000",
        "https://example.com:bad",
    ],
)
def test_invalid_origin_rejected(origin):
    with pytest.raises(ValueError, match="APP_ORIGIN"):
        runtime.validate({**configuration(), "APP_ORIGIN": origin})


@pytest.mark.parametrize(
    "value", ["", "sqlite:///private-secret", "postgresql://", "https://private-secret.example"]
)
def test_invalid_database_rejected_without_secret(value):
    with pytest.raises(ValueError) as error:
        runtime.database_url(value)
    assert "private-secret" not in str(error.value)


@pytest.mark.parametrize(
    "change",
    [{"RAILWAY_VOLUME_MOUNT_PATH": ""}, {"RAILWAY_VOLUME_MOUNT_PATH": "/wrong"}, {"PORT": "8000"}],
)
def test_wrong_volume_or_port_rejected(change):
    with pytest.raises(ValueError):
        runtime.validate({**configuration(), **change})

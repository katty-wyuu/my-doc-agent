import importlib.util
import os
import runpy
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

spec = importlib.util.spec_from_file_location(
    "railway_runtime", Path(__file__).resolve().parents[3] / "deploy/railway/runtime.py"
)
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


def test_application_home_in_real_child(tmp_path):
    original = {**os.environ, "HOME": "/root", "DATABASE_URL": "fake-database"}
    account = SimpleNamespace(pw_dir=str(tmp_path), pw_name="paperplane")
    environment = runtime.application_environment(original, account)
    result = subprocess.run(
        [sys.executable, "-c", "from pathlib import Path; print(Path.home())"],
        env=environment, check=True, capture_output=True, text=True,
    )
    assert result.stdout.strip() == str(tmp_path)
    assert environment["USER"] == environment["LOGNAME"] == "paperplane"
    assert environment["DATABASE_URL"] == original["DATABASE_URL"]
    assert original["HOME"] == "/root"


def test_start_environment_reaches_migration_and_supervisor(monkeypatch, tmp_path):
    import pwd

    account = SimpleNamespace(pw_dir=str(tmp_path), pw_name="paperplane", pw_uid=1000, pw_gid=1000)
    monkeypatch.setitem(sys.modules, "runtime", runtime)
    monkeypatch.setattr(pwd, "getpwnam", lambda name: account)
    monkeypatch.setattr(Path, "mkdir", Mock())
    monkeypatch.setattr(os, "chown", Mock())
    for key, value in {**configuration(), "HOME": "/root"}.items():
        monkeypatch.setenv(key, value)
    # Track environment mutations so pytest restores the parent process afterward.
    for key in ("USER", "LOGNAME", "SECURE_COOKIES", "UPLOAD_DIR", "AI_KEY_FILE"):
        monkeypatch.setenv(key, os.environ.get(key, ""))

    observed = []

    def record(*args, **kwargs):
        observed.append((os.environ["HOME"], os.environ["USER"], os.environ["LOGNAME"]))

    monkeypatch.setattr(subprocess, "run", record)
    monkeypatch.setattr(os, "execvp", record)
    runpy.run_path(str(Path(__file__).resolve().parents[3] / "deploy/railway/start.py"))
    assert observed == [(str(tmp_path), "paperplane", "paperplane")] * 3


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

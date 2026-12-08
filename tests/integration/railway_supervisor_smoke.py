"""Run as root in the deployment image with an isolated PostgreSQL and tmpfs volume."""

import json
import os
import pwd
import re
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from threading import Event
from urllib.error import URLError
from urllib.request import urlopen


def main():
    assert os.getuid() == 0, "Supervisor smoke test must start as root"
    account = pwd.getpwnam("paperplane")
    configuration = Path("/app/deploy/railway/nginx.conf")
    current = configuration.read_text()
    environment = {**os.environ, "HOME": account.pw_dir}
    with tempfile.TemporaryDirectory() as directory:
        os.chmod(directory, 0o755)
        # A root-owned pipe reproduces Supervisor's log descriptors after setuid.
        for old, expected in (
            (current.replace("error_log stderr", "error_log /dev/stderr"), "/dev/stderr"),
            (current.replace("access_log off", "access_log /dev/stdout"), "/dev/stdout"),
        ):
            broken = Path(directory) / "old.conf"
            broken.write_text(old)
            result = subprocess.run(
                ["nginx", "-t", "-c", str(broken)],
                user=account.pw_uid,
                group=account.pw_gid,
                env=environment,
                capture_output=True,
                text=True,
            )
            assert result.returncode != 0, "Old logging configuration unexpectedly passed"
            assert expected in result.stderr and "Permission denied" in result.stderr, result.stderr
        result = subprocess.run(
            ["nginx", "-t", "-c", str(configuration)],
            user=account.pw_uid,
            group=account.pw_gid,
            env=environment,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr

        logs = Path(directory) / "startup.log"
        with logs.open("w") as output:
            process = subprocess.Popen(
                ["python", "deploy/railway/start.py"],
                cwd="/app",
                stdout=output,
                stderr=output,
                start_new_session=True,
            )
            try:
                deadline = time.monotonic() + 60
                while True:
                    text = logs.read_text()
                    assert process.poll() is None, "Application startup exited"
                    assert "FATAL" not in text and "Permission denied" not in text, text
                    ready = all(
                        f"success: {name} entered RUNNING state" in text
                        for name in ("backend", "nginx")
                    )
                    if ready:
                        try:
                            with urlopen("http://127.0.0.1:8080/api/health", timeout=2) as response:
                                assert response.status == 200
                                assert json.load(response) == {"status": "ok"}
                            with urlopen("http://127.0.0.1:8080/", timeout=2) as response:
                                assert response.status == 200
                                assert (
                                    response.read() == Path("/app/static/index.html").read_bytes()
                                )
                            break
                        except URLError:
                            pass
                    assert time.monotonic() < deadline, "Timed out waiting for full application"
                    Event().wait(0.1)
                for name in ("backend", "nginx"):
                    match = re.search(rf"spawned: '{name}' with pid (\d+)", text)
                    assert match, name
                    status = Path(f"/proc/{match[1]}/status").read_text()
                    uid = re.search(r"^Uid:\s+(\d+)\s+(\d+)", status, re.MULTILINE)
                    assert uid and all(int(value) == account.pw_uid for value in uid.groups()), name
                print(
                    "PASS: old log errors reproduced; migration, Supervisor, non-root services, "
                    "static page and proxied database health verified"
                )
            finally:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=25)
                print(logs.read_text())


if __name__ == "__main__":
    main()

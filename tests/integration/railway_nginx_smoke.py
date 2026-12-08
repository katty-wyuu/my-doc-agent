"""Run inside the Railway image as paperplane, without a database or volume."""

import os
import subprocess
import tempfile
import time
from pathlib import Path
from threading import Event
from urllib.error import URLError
from urllib.request import urlopen


def main():
    assert os.getuid() != 0, "Smoke test must run as the application user"
    configuration = Path("/app/deploy/railway/nginx.conf")
    original = configuration.read_text()
    old = "\n".join(
        line
        for line in original.splitlines()
        if not any(
            name in line for name in ("fastcgi_temp_path", "uwsgi_temp_path", "scgi_temp_path")
        )
    )
    with tempfile.TemporaryDirectory() as directory:
        broken = Path(directory) / "old.conf"
        broken.write_text(old)
        result = subprocess.run(
            ["nginx", "-t", "-c", str(broken)],
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0, "Old configuration unexpectedly passed"
        assert "/var/lib/nginx/fastcgi" in result.stderr and "Permission denied" in result.stderr
    subprocess.run(["nginx", "-t", "-c", str(configuration)], check=True)
    process = subprocess.Popen(["nginx", "-c", str(configuration), "-g", "daemon off;"])
    try:
        deadline = time.monotonic() + 10
        while True:
            assert process.poll() is None, "Nginx exited before serving HTTP"
            try:
                with urlopen("http://127.0.0.1:8080/", timeout=1) as response:
                    assert response.status == 200
                    assert response.read() == Path("/app/static/index.html").read_bytes()
                break
            except URLError:
                if time.monotonic() >= deadline:
                    raise
                Event().wait(0.05)
        for name in ("client", "proxy", "fastcgi", "uwsgi", "scgi"):
            path = Path(f"/tmp/paperplane-{name}")
            assert path.is_dir() and os.access(path, os.W_OK), path
        print("PASS: old failure reproduced; non-root config, startup and HTTP 200 verified")
    finally:
        process.terminate()
        process.wait(timeout=10)


if __name__ == "__main__":
    main()

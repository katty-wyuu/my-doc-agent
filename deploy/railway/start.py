import os
import pwd
import subprocess
import sys
from pathlib import Path

from runtime import application_environment, validate

try:
    configuration = validate(os.environ)
except ValueError as error:
    print(f"Deployment configuration error: {error}", file=sys.stderr)
    sys.exit(1)

os.environ.update(configuration)
account = pwd.getpwnam("paperplane")
os.environ.update(application_environment(os.environ, account))
for directory in (Path("/app/persistent"), Path("/app/persistent/uploads")):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chown(directory, account.pw_uid, account.pw_gid)


# Run migrations as the application user; do not start a partially migrated service.
def application_user():
    os.initgroups(account.pw_name, account.pw_gid)
    os.setgid(account.pw_gid)
    os.setuid(account.pw_uid)


subprocess.run(["alembic", "upgrade", "head"], check=True, preexec_fn=application_user)
subprocess.run(
    ["nginx", "-t", "-c", "/app/deploy/railway/nginx.conf"],
    check=True,
    preexec_fn=application_user,
)
os.execvp("supervisord", ["supervisord", "-n", "-c", "/app/deploy/railway/supervisord.conf"])

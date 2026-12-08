"""Validate deployment settings without logging credentials."""

from urllib.parse import urlsplit


def application_environment(environment, account) -> dict[str, str]:
    return {
        **environment,
        "HOME": account.pw_dir,
        "USER": account.pw_name,
        "LOGNAME": account.pw_name,
    }


def database_url(value: str) -> str:
    for prefix in ("postgres://", "postgresql://", "postgresql+asyncpg://"):
        if value.startswith(prefix):
            if not value[len(prefix) :] or not urlsplit(value).hostname:
                break
            return "postgresql+asyncpg://" + value[len(prefix) :]
    raise ValueError("DATABASE_URL must be a PostgreSQL connection URL")


def validate(environment) -> dict[str, str]:
    origin = environment.get("APP_ORIGIN", "")
    try:
        parsed = urlsplit(origin)
        valid_origin = (
            parsed.scheme == "https"
            and parsed.hostname
            and not parsed.username
            and not parsed.password
            and not parsed.path
            and not parsed.query
            and not parsed.fragment
            and parsed.port in (None, 443)
        )
    except ValueError:
        valid_origin = False
    if not valid_origin:
        raise ValueError(
            "APP_ORIGIN must be the exact HTTPS public origin, without a trailing slash"
        )
    if environment.get("RAILWAY_VOLUME_MOUNT_PATH") != "/app/persistent":
        raise ValueError("Mount a Railway volume at /app/persistent before starting")
    if environment.get("PORT", "8080") != "8080":
        raise ValueError("Set PORT=8080 and use public domain target port 8080")
    return {
        "DATABASE_URL": database_url(environment.get("DATABASE_URL", "")),
        "APP_ORIGIN": origin,
        "SECURE_COOKIES": "true",
        "UPLOAD_DIR": "/app/persistent/uploads",
        "AI_KEY_FILE": "/app/persistent/ai.key",
    }

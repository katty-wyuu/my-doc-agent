"""Account credentials use authenticated encryption; the master key lives outside the DB."""

import os

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

from app.core.config import settings


def cipher(*, create: bool = False) -> Fernet:
    try:
        if settings.ai_encryption_key:
            return Fernet(settings.ai_encryption_key.encode())
        path = settings.ai_key_file
        if create and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            try:
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                pass
            else:
                with os.fdopen(fd, "wb") as output:
                    output.write(Fernet.generate_key())
                    output.flush()
                    os.fsync(output.fileno())
        return Fernet(path.read_bytes())
    except (OSError, ValueError):
        raise HTTPException(503, "密钥存储不可用，请检查服务端加密配置或重新填写 API Key") from None


def encrypt(key: str) -> str:
    return cipher(create=True).encrypt(key.encode()).decode()


def decrypt(value: str) -> str:
    try:
        return cipher().decrypt(value.encode()).decode()
    except (InvalidToken, ValueError, UnicodeError):
        raise HTTPException(
            503, "已保存密钥无法读取，请恢复服务端加密配置或重新填写 API Key"
        ) from None

"""按老师 JWT 示例生成带过期时间的登录 Token。"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from jose import jwt


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def create_access_token(data):
    """生成Token"""
    secret = os.getenv("SECRET_KEY")
    if not secret:
        raise ValueError("请先在项目 .env 配置 SECRET_KEY")

    payload = data.copy()
    now = datetime.now(timezone.utc)
    minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    payload.update({"iat": now, "exp": now + timedelta(minutes=minutes)})
    return jwt.encode(payload, secret, algorithm=os.getenv("ALGORITHM", "HS256"))


def verify_token(token):
    secret = os.getenv("SECRET_KEY")
    if not secret:
        raise ValueError("请先在项目 .env 配置 SECRET_KEY")
    return jwt.decode(token, secret, algorithms=[os.getenv("ALGORITHM", "HS256")])

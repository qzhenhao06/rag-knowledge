"""从 URL 参数或 Authorization 请求头识别当前用户。"""

from fastapi import HTTPException, Request
from jose import JWTError

from common.JWTUtil import verify_token


def get_current_user(request: Request):
    # 原生 EventSource 可以在 URL 中传 token；普通客户端也可使用 Bearer 请求头。
    #前端请求中获取 Token → 验证 Token → 提取用户名 → 交给业务接口
    token = request.query_params.get("token")
    if not token:
        scheme, _, value = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() == "bearer":
            token = value.strip()
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")

    try:
        payload = verify_token(token)
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="登录已过期或无效") from None
    username = payload.get("username")
    if not username:
        raise HTTPException(status_code=401, detail="登录凭据无效")
    return username

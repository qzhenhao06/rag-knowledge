"""注册与登录接口的请求数据。"""

from pydantic import BaseModel


class RegisterUser(BaseModel):
    username: str
    password: str
    email: str


class LoginUser(BaseModel):
    username: str
    password: str

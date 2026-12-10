"""用户注册与登录路由。"""

from fastapi import APIRouter

from users.entity.UsersEntity import LoginUser, RegisterUser
from users.service import UsersService


users_router = APIRouter()


@users_router.post("/register")
def register(user: RegisterUser):
    return UsersService.register(user)


@users_router.post("/login")
def login(user: LoginUser):
    return UsersService.login(user)

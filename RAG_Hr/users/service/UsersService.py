"""用户注册与登录的简单业务流程。"""

import pymysql

from common.JWTUtil import create_access_token
from common.PasswordEncryptionUtil import hash_password, verify_password
from users.dao import UsersDao


def register(user):
    username = user.username.strip()
    email = user.email.strip()
    if not username or not user.password or not email:
        return {"code": 400, "msg": "用户名、密码和邮箱不能为空", "data": None}
    if len(user.password.encode("utf-8")) > 72:
        return {"code": 400, "msg": "密码不能超过 72 字节", "data": None}

    try:
        if UsersDao.find_user(username):
            return {"code": 400, "msg": "用户名已存在", "data": None}
        password_hash = hash_password(user.password)
        UsersDao.add_user(username, password_hash, email)
    except pymysql.IntegrityError:
        return {"code": 400, "msg": "用户名已存在", "data": None}
    except (pymysql.MySQLError, ValueError):
        return {"code": 500, "msg": "数据库不可用，请检查 MySQL 配置", "data": None}
    return {"code": 200, "msg": "注册成功", "data": {"username": username}}


def login(user):
    username = user.username.strip()
    if not username or not user.password:
        return {"code": 400, "msg": "用户名和密码不能为空", "data": None}

    try:
        saved_user = UsersDao.find_user(username)
    except (pymysql.MySQLError, ValueError):
        return {"code": 500, "msg": "数据库不可用，请检查 MySQL 配置", "data": None}
    if not saved_user or not verify_password(user.password, saved_user["password"]):
        return {"code": 400, "msg": "用户名或密码错误", "data": None}

    #验证用户输入的密码是否匹配，通过就生成 JWTtoken
    try:
        token = create_access_token({"user_id": saved_user["id"], "username": saved_user["username"]})
    except ValueError:
    #用户名和Token返回前端
        return {"code": 500, "msg": "JWT 配置不完整", "data": None}
    return {"code": 200, "msg": "登录成功", "data": {"username": saved_user["username"], "token": token}}

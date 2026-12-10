"""HR RAG 的 FastAPI 入口。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymysql import MySQLError

from chat.controller.ChatController import chat_router
from chat.controller.HistoryController import history_router
from common.MySQLUtil import init_db
from users.controller.UsersController import users_router


@asynccontextmanager
async def lifespan(app):
    # 启动时只创建不存在的数据库和表；未配置 MySQL 时保留聊天接口可用。
    try:
        init_db()
    except (ValueError, MySQLError) as error:
        print("MySQL 初始化未完成：", type(error).__name__)
    yield


app = FastAPI(lifespan=lifespan)

# 与老师案例一致，允许本地前端跨域访问。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(history_router, prefix="/history", tags=["history"])
app.include_router(users_router, prefix="/users", tags=["users"])


if __name__ == "__main__":
    import uvicorn

    # EventSource 可通过 URL 传 token，关闭访问日志以免记录完整查询串。
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False, access_log=False)

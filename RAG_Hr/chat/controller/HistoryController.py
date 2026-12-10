"""当前登录用户的历史会话接口。"""

from fastapi import APIRouter, Depends, HTTPException

from chat.service import HistoryService
from common.AuthUtil import get_current_user


history_router = APIRouter()


@history_router.get("/queryHistoryMenu")
#查询历史菜单（目录）
def query_history_menu(username: str = Depends(get_current_user)):
    return HistoryService.query_history_menu(username)


@history_router.get("/conversationLog")
#点击某个目录，读取里面聊天内容
def conversation_log(historyId: int, username: str = Depends(get_current_user)):
    if not HistoryService.owns_conversation(username, historyId):
        raise HTTPException(status_code=404, detail="会话不存在")
    return HistoryService.conversation_log(username, historyId)

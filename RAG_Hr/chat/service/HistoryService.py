"""将历史查询结果整理为前端需要的菜单和消息列表。"""

from chat.dao import HistoryDao


def owns_conversation(username, history_id):
    """检查会话归属"""
    return HistoryDao.find_root(username, history_id) is not None


def query_history_menu(username):
    """整理左侧历史会话菜单"""
    rows = HistoryDao.query_history_menu(username)
    data = []
    for row in rows:
        data.append({
            "historyId": row["history_id"],
            "title": row["question"],
            "time": row["create_time"].strftime("%Y-%m-%d %H:%M:%S"),
            "active": "false",
        })
    return {"code": 200, "msg": "查询成功", "data": data}


def conversation_log(username, history_id):
    """把数据库的问答记录转换为聊天界面需要的消息格式"""
    rows = HistoryDao.conversation_log(username, history_id)
    data = []
    for row in rows:
        data.append({"role": "user", "content": row["question"]})
        data.append({"role": "assistant", "content": row["answer"]})
    return {"code": 200, "msg": "查询成功", "data": data}

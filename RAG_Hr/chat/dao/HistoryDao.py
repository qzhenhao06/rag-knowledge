"""历史会话的基础 MySQL 查询。"""

from common.MySQLUtil import close_mysql_conn, get_mysql_conn


def find_root(username, history_id):
    """确认会话是否属于当前用户"""
    conn = get_mysql_conn()
    cursor = conn.cursor()
    try:
        #要求同时满足三个条件
        # 1.会话编号匹配 2.用户名匹配 3，必须是第一条记录
        sql = "SELECT history_id FROM history WHERE history_id=%s AND username=%s AND parent_id=0"
        cursor.execute(sql, (history_id, username))
        return cursor.fetchone()
    finally:
        close_mysql_conn(cursor, conn)


def query_history_menu(username):
    """查询历史会话列表"""
    conn = get_mysql_conn()
    cursor = conn.cursor()
    try:
        sql = "SELECT history_id, question, create_time FROM history WHERE username=%s AND parent_id=0 ORDER BY history_id DESC"
        cursor.execute(sql, (username,))
        return cursor.fetchall()
    finally:
        close_mysql_conn(cursor, conn)


def conversation_log(username, history_id):
    """查询完整聊天记录"""
    conn = get_mysql_conn()
    cursor = conn.cursor()
    try:
        sql = "SELECT question, answer FROM history WHERE username=%s AND (history_id=%s OR parent_id=%s) ORDER BY history_id ASC"
        cursor.execute(sql, (username, history_id, history_id))
        return cursor.fetchall()
    finally:
        close_mysql_conn(cursor, conn)

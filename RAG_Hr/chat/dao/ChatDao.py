"""保存一轮完整的问答记录。"""

from common.MySQLUtil import close_mysql_conn, get_mysql_conn


def save_conversation_result(question, username, parent_id, answer):
    """保存一轮完整的问答记录到MySQL的history表
    并返回新记录的history_id
    """
    conn = get_mysql_conn()
    cursor = conn.cursor()
    try:
        sql = "INSERT INTO history (question, username, parent_id, answer) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (question, username, parent_id, answer))
        conn.commit()
        return cursor.lastrowid
    finally:
        close_mysql_conn(cursor, conn)

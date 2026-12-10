"""用户表的两条基础 SQL 操作。"""

from common.MySQLUtil import close_mysql_conn, get_mysql_conn


def find_user(username):
    """根据用户名查找用户。"""
    conn = get_mysql_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, username, password FROM users WHERE username=%s", (username,))
        return cursor.fetchone()
    finally:
        close_mysql_conn(cursor, conn)


def add_user(username, password_hash, email):
    """添加用户。"""
    conn = get_mysql_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password, email) VALUES (%s, %s, %s)",
            (username, password_hash, email),
        )
        conn.commit()
    finally:
        close_mysql_conn(cursor, conn)

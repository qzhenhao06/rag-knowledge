"""使用 PyMySQL 连接并初始化 HR RAG 数据库。"""

import os
import re
from pathlib import Path

import pymysql
from dotenv import load_dotenv


PROJECT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_DIR / ".env")


def get_mysql_conn(with_database=True):
    """返回字典游标连接；建库时可先不选择数据库。"""
    user = os.getenv("MYSQL_USER", "")
    password = os.getenv("MYSQL_PASSWORD", "")
    if not user or not password:
        raise ValueError("请先在项目 .env 配置 MYSQL_USER 和 MYSQL_PASSWORD")

    options = {
        "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": user,
        "password": password,
        "charset": os.getenv("MYSQL_CHARSET", "utf8mb4"),
        "cursorclass": pymysql.cursors.DictCursor,
        "connect_timeout": 5,
    }
    if with_database:
        options["database"] = os.getenv("MYSQL_DATABASE", "hr_rag")
    return pymysql.connect(**options)


def close_mysql_conn(cursor, conn):
    cursor.close()
    conn.close()


def init_db():
    """创建不存在的数据库及 users、history 两张表。"""
    database = os.getenv("MYSQL_DATABASE", "hr_rag")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", database):
        raise ValueError("MYSQL_DATABASE 只能包含英文字母、数字和下划线")

    conn = get_mysql_conn(with_database=False)
    cursor = conn.cursor()
    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"USE `{database}`")
        # SQL 文件只包含两条建表语句；逐条执行，已有表不会被覆盖。
        sql_text = (PROJECT_DIR / "sql" / "init.sql").read_text(encoding="utf-8")
        for statement in sql_text.split(";"):
            if statement.strip():
                cursor.execute(statement)
        conn.commit()
        print("MySQL 数据库与 users、history 表已检查：", database)
    finally:
        close_mysql_conn(cursor, conn)

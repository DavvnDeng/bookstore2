import logging
import os
# 导入 psycopg2 库代替 sqlite3
import psycopg2
#import sqlite3 as sqlite
import threading
from typing import Optional

# 数据库连接参数 - 请根据您的本地PostgreSQL配置进行修改
# 注意：出于安全考虑，实际应用中这些配置应该从环境变量或配置文件中读取
DB_HOST = "127.0.0.1"
DB_PORT = "5432"
DB_NAME = "bookstore" # 替换为你的数据库名
DB_USER = "postgres"     # 替换为你的用户名
DB_PASSWORD = "041226" # 替换为你的密码

class Store:
    #database: str

    def __init__(self):
        #self.database = os.path.join(db_path, "be.db")
        self.init_tables()

    def init_tables(self):
        # 建立连接和游标
        conn: Optional[psycopg2.connection] = None
        try:
            conn = self.get_db_conn()
            cur = conn.cursor()

            # 创建书籍表（被库存与订单引用）
            cur.execute('''
                CREATE TABLE IF NOT EXISTS book (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    author TEXT,
                    publisher TEXT,
                    original_title TEXT,
                    translator TEXT,
                    pub_year TEXT,
                    pages INTEGER,
                    price NUMERIC(10,2),
                    currency_unit TEXT,
                    binding TEXT,
                    isbn TEXT,
                    author_intro TEXT,
                    book_intro TEXT,
                    content TEXT,
                    tags TEXT,
                    picture BYTEA
                );
            ''')

            # 启用并创建全文/模糊索引（pg_trgm）
            try:
                cur.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_book_title_trgm ON book USING GIN (title gin_trgm_ops);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_book_tags_trgm ON book USING GIN (tags gin_trgm_ops);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_book_content_trgm ON book USING GIN (content gin_trgm_ops);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_book_intro_trgm ON book USING GIN (book_intro gin_trgm_ops);")
            except Exception as _e:
                # 索引创建失败不影响基本功能
                pass

            # 创建用户表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS "user" (
                    user_id TEXT PRIMARY KEY,
                    password TEXT NOT NULL,
                    balance NUMERIC(10,2) NOT NULL DEFAULT 0,
                    token TEXT,
                    terminal TEXT
                );
            ''')

            # 创建充值记录表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS recharge_record (
                    record_id SERIAL PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    money NUMERIC(10,2) NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES "user"(user_id)
                );
            ''')

            # 创建商店表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS store (
                    store_id TEXT PRIMARY KEY,
                    seller_id TEXT NOT NULL,
                    FOREIGN KEY (seller_id) REFERENCES "user"(user_id)
                );
            ''')

            # 创建库存表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS inventory (
                    store_id TEXT NOT NULL,
                    book_id TEXT NOT NULL,
                    book_info TEXT NOT NULL,
                    amount INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (store_id, book_id),
                    FOREIGN KEY (store_id) REFERENCES store(store_id),
                    FOREIGN KEY (book_id) REFERENCES book(id)
                );
            ''')

            # 创建订单表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS "order" (
                    order_id TEXT PRIMARY KEY,
                    buyer_id TEXT NOT NULL,
                    store_id TEXT NOT NULL,
                    total_price NUMERIC(10,2) NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (buyer_id) REFERENCES "user"(user_id),
                    FOREIGN KEY (store_id) REFERENCES store(store_id)
                );
            ''')

            # 创建订单详情表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS order_detail (
                    order_id TEXT NOT NULL,
                    book_id TEXT NOT NULL,
                    count INTEGER NOT NULL,
                    each_price NUMERIC(10,2) NOT NULL,
                    PRIMARY KEY (order_id, book_id),
                    FOREIGN KEY (order_id) REFERENCES "order"(order_id),
                    FOREIGN KEY (book_id) REFERENCES book(id)
                );
            ''')

            conn.commit()
            logging.info("Tables created successfully.")
        except psycopg2.Error as e:
            logging.error(e)
            if conn:
                conn.rollback()

    def get_db_conn(self):
        return psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )


database_instance: Store = None
# global variable for database sync
init_completed_event = threading.Event()


def init_database():
    global database_instance
    database_instance = Store()


def get_db_conn():
    global database_instance
    return database_instance.get_db_conn()

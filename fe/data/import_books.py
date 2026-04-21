#/usr/bin/env python3
"""
从SQLite数据库导入书籍数据到PostgreSQL数据库
"""
import sqlite3
import psycopg2
import sys
import os
from pathlib import Path

# SQLite数据库路径：默认使用脚本所在目录下的 book_lx.db
SQLITE_DB_PATH = str(Path(__file__).resolve().parent / "book_lx.db")

# PostgreSQL连接配置
PG_CONFIG = {
    "host": "127.0.0.1",
    "port": 5432,
    "database": "bookstore",
    "user": "postgres",
    "password": "041226"  # 修改为PostgreSQL密码
}

def migrate_books():
    """从SQLite迁移书籍数据到PostgreSQL"""
    
    # 检查SQLite文件是否存在
    if not os.path.exists(SQLITE_DB_PATH):
        print(f"SQLite数据库文件不存在: {SQLITE_DB_PATH}")
        return False
    
    try:
        # 连接SQLite数据库
        print(f"连接SQLite数据库: {SQLITE_DB_PATH}")
        sqlite_conn = sqlite3.connect(SQLITE_DB_PATH)
        sqlite_cursor = sqlite_conn.cursor()
        
        # 查询所有书籍
        sqlite_cursor.execute("""
            SELECT id, title, author, publisher, original_title, translator,
                   pub_year, pages, price, currency_unit, binding, isbn,
                   author_intro, book_intro, content, tags, picture
            FROM book
        """)
        books = sqlite_cursor.fetchall()
        print(f"SQLite中找到 {len(books)} 本书籍")
        
        if len(books) == 0:
            print("没有找到书籍数据")
            return False
        
        # 连接PostgreSQL数据库
        print(f"连接PostgreSQL数据库...")
        pg_conn = psycopg2.connect(**PG_CONFIG)
        pg_cursor = pg_conn.cursor()
        
        # 创建book表
        pg_cursor.execute("""
            CREATE TABLE IF NOT EXISTS book (
                id TEXT PRIMARY KEY,
                title TEXT,
                author TEXT,
                publisher TEXT,
                original_title TEXT,
                translator TEXT,
                pub_year TEXT,
                pages INTEGER,
                price INTEGER,
                currency_unit TEXT,
                binding TEXT,
                isbn TEXT,
                author_intro TEXT,
                book_intro TEXT,
                content TEXT,
                tags TEXT,
                picture BYTEA
            )
        """)
        
        # 导入书籍
        inserted_count = 0
        failed_count = 0
        
        for book in books:
            try:
                pg_cursor.execute("""
                    INSERT INTO book (
                        id, title, author, publisher, original_title, translator,
                        pub_year, pages, price, currency_unit, binding, isbn,
                        author_intro, book_intro, content, tags, picture
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        author = EXCLUDED.author,
                        publisher = EXCLUDED.publisher,
                        original_title = EXCLUDED.original_title,
                        translator = EXCLUDED.translator,
                        pub_year = EXCLUDED.pub_year,
                        pages = EXCLUDED.pages,
                        price = EXCLUDED.price,
                        currency_unit = EXCLUDED.currency_unit,
                        binding = EXCLUDED.binding,
                        isbn = EXCLUDED.isbn,
                        author_intro = EXCLUDED.author_intro,
                        book_intro = EXCLUDED.book_intro,
                        content = EXCLUDED.content,
                        tags = EXCLUDED.tags,
                        picture = EXCLUDED.picture
                """, book)
                # 每条成功后立即提交，防止单条错误导致整个事务中止
                pg_conn.commit()
                inserted_count += 1
            except psycopg2.Error as e:
                # 清理当前事务状态并记录失败，继续导入下一条
                try:
                    pg_conn.rollback()
                except Exception:
                    pass
                failed_count += 1
                print(f"⚠️  导入书籍失败 - ID: {book[0]}, 错误: {e}")
        
        print(f"\n📊导入结果统计:")
        print(f"  成功导入: {inserted_count} 本")
        print(f"  导入失败: {failed_count} 本")
        
        # 关闭连接
        sqlite_cursor.close()
        sqlite_conn.close()
        pg_cursor.close()
        pg_conn.close()
        
        return True
    
    except sqlite3.Error as e:
        print(f"SQLite错误: {e}")
        return False
    except psycopg2.Error as e:
        print(f"PostgreSQL错误: {e}")
        print("请确保:")
        print(f"   1. PostgreSQL服务器运行在 {PG_CONFIG['host']}:{PG_CONFIG['port']}")
        print(f"   2. 数据库 '{PG_CONFIG['database']}' 已创建")
        print(f"   3. 用户 '{PG_CONFIG['user']}' 存在且有访问权限")
        print(f"   4. 密码正确（当前配置为空，如需修改请编辑脚本）")
        return False
    except Exception as e:
        print(f"未知错误: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("书籍数据导入工具 (SQLite -> PostgreSQL)")
    print("=" * 60)
    print()
    
    success = migrate_books()
    
    print()
    print("=" * 60)
    if success:
        print("导入完成!")
    else:
        print("导入失败，请检查配置")
        sys.exit(1)

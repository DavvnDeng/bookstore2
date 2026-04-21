import sqlite3 as sqlite
import json
import base64
from be.model import error
from be.model import db_conn
import psycopg2 #替换 sqlite3

class Seller(db_conn.DBConn):
    def __init__(self):
        db_conn.DBConn.__init__(self)

    def add_book(
        self,
        user_id: str,
        store_id: str,
        book_id: str,
        book_json_str: str,
        stock_level: int,
    ):
        conn = self.conn
        try:
            cur = conn.cursor()
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id)
            if not self.store_id_exist(store_id):
                return error.error_non_exist_store_id(store_id)
            if self.book_id_exist(store_id, book_id):
                return error.error_exist_book_id(book_id)

            # 落库书籍基础信息，确保 price 可用于订单计算
            book_data = json.loads(book_json_str) if isinstance(book_json_str, str) else book_json_str
            tags = book_data.get("tags", [])
            if isinstance(tags, list):
                tags = "\n".join(tags)
            pictures = book_data.get("pictures") or []
            picture_data = None
            if isinstance(pictures, list) and len(pictures) > 0:
                try:
                    picture_data = base64.b64decode(pictures[0])
                except Exception:
                    picture_data = None

            cur.execute(
                """
                INSERT INTO book (
                    id, title, author, publisher, original_title, translator,
                    pub_year, pages, price, currency_unit, binding, isbn,
                    author_intro, book_intro, content, tags, picture
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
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
                """,
                (
                    book_id,
                    book_data.get("title"),
                    book_data.get("author"),
                    book_data.get("publisher"),
                    book_data.get("original_title"),
                    book_data.get("translator"),
                    book_data.get("pub_year"),
                    book_data.get("pages"),
                    book_data.get("price"),
                    book_data.get("currency_unit"),
                    book_data.get("binding"),
                    book_data.get("isbn"),
                    book_data.get("author_intro"),
                    book_data.get("book_intro"),
                    book_data.get("content"),
                    tags,
                    picture_data,
                ),
            )

            #更新库存
            cur.execute('''
                INSERT into inventory(store_id, book_id, book_info, amount)
                VALUES (%s, %s, %s, %s)
            ''', (store_id, book_id, book_json_str, stock_level))

            cur.close()
            conn.commit()
        except psycopg2.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"

    def add_stock_level(
        self, user_id: str, store_id: str, book_id: str, add_stock_level: int
    ):
        conn = self.conn
        try:
            cur = conn.cursor()
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id)
            if not self.store_id_exist(store_id):
                return error.error_non_exist_store_id(store_id)
            if not self.book_id_exist(store_id, book_id):
                return error.error_non_exist_book_id(book_id)

            cur.execute(
                "UPDATE inventory SET amount = amount + %s "
                "WHERE store_id = %s AND book_id = %s",
                (add_stock_level, store_id, book_id),
            )
            cur.close()
            conn.commit()
        except psycopg2.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"

    def ship_order(self, user_id: str, store_id: str, order_id: str):
        conn = self.conn
        try:
            cur = conn.cursor()

            # 校验店铺归属
            cur.execute(
                "SELECT seller_id FROM store WHERE store_id = %s",
                (store_id,),
            )
            row = cur.fetchone()
            if row is None:
                return error.error_non_exist_store_id(store_id)
            if row[0] != user_id:
                return error.error_authorization_fail()

            # 校验订单状态
            cur.execute(
                "SELECT status FROM \"order\" WHERE order_id = %s AND store_id = %s",
                (order_id, store_id),
            )
            row = cur.fetchone()
            if row is None:
                return error.error_invalid_order_id(order_id)
            status = row[0]
            if status != "paid":
                return error.error_order_status_mismatch(order_id, "paid", status)

            # 更新状态为已发货
            cur.execute(
                "UPDATE \"order\" SET status = %s, update_time = NOW() WHERE order_id = %s",
                ("shipped", order_id),
            )

            cur.close()
            conn.commit()
        except psycopg2.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"

    def create_store(self, user_id: str, store_id: str) -> (int, str):
        conn = self.conn
        try:
            cur = conn.cursor()
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id)
            if self.store_id_exist(store_id):
                return error.error_exist_store_id(store_id)
            cur.execute(
                "INSERT into store(store_id, seller_id)" "VALUES (%s, %s)",
                (store_id, user_id),
            )
            cur.close()
            conn.commit()
        except psycopg2.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))
        return 200, "ok"

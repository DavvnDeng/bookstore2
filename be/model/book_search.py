import psycopg2
from typing import List, Dict, Tuple
from be.model import db_conn, error


class BookSearch(db_conn.DBConn):
    def __init__(self):
        super().__init__()

    def search(
        self,
        keyword: str,
        fields: List[str],
        store_id: str | None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[int, str, Dict]:
        if not keyword or not keyword.strip():
            return 400, "keyword is required", {"total": 0, "items": []}
        page = max(1, int(page or 1))
        page_size = max(1, min(100, int(page_size or 20)))
        offset = (page - 1) * page_size

        # 允许的字段，toc 作为 content 的别名
        field_map = {
            "title": "b.title",
            "tags": "b.tags",
            "content": "b.content",
            "book_intro": "b.book_intro",
            "toc": "b.content",
        }
        use_fields = [f for f in fields or [] if f in field_map]
        if not use_fields:
            use_fields = ["title", "tags", "content", "book_intro"]

        where_clauses = []
        params = []
        like = f"%{keyword}%"
        for f in use_fields:
            where_clauses.append(f"{field_map[f]} ILIKE %s")
            params.append(like)
        where_sql = " OR ".join(where_clauses)

        try:
            cur = self.conn.cursor()

            if store_id:
                # 统计总数（指定店铺）
                count_sql = (
                    "SELECT COUNT(*) FROM book b JOIN inventory i ON i.book_id = b.id AND i.store_id = %s "
                    f"WHERE ({where_sql})"
                )
                cur.execute(count_sql, [store_id] + params)
                total = cur.fetchone()[0]

                # 查询结果
                select_sql = (
                    "SELECT b.id, b.title, b.author, b.price, b.tags "
                    "FROM book b JOIN inventory i ON i.book_id = b.id AND i.store_id = %s "
                    f"WHERE ({where_sql}) "
                    "ORDER BY b.id ASC "
                    "LIMIT %s OFFSET %s"
                )
                cur.execute(select_sql, [store_id] + params + [page_size, offset])
            else:
                # 全站统计
                count_sql = f"SELECT COUNT(*) FROM book b WHERE ({where_sql})"
                cur.execute(count_sql, params)
                total = cur.fetchone()[0]

                # 全站查询
                select_sql = (
                    "SELECT b.id, b.title, b.author, b.price, b.tags "
                    f"FROM book b WHERE ({where_sql}) "
                    "ORDER BY b.id ASC "
                    "LIMIT %s OFFSET %s"
                )
                cur.execute(select_sql, params + [page_size, offset])

            items = []
            for row in cur.fetchall():
                bid, title, author, price, tags = row
                tags_list = []
                if isinstance(tags, str) and tags:
                    tags_list = [t for t in tags.split("\n") if t]
                items.append({
                    "id": bid,
                    "title": title,
                    "author": author,
                    "price": float(price) if price is not None else None,
                    "tags": tags_list,
                })

            cur.close()
            return 200, "ok", {"total": int(total), "page": page, "page_size": page_size, "items": items}
        except psycopg2.Error as e:
            return 528, f"{str(e)}", {"total": 0, "items": []}
        except BaseException as e:
            return 530, f"{str(e)}", {"total": 0, "items": []}

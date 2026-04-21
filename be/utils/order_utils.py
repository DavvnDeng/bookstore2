import psycopg2
from be.model import db_conn
from be.model import error

class OrderUtils:
    @staticmethod
    def restore_inventory(conn, order_id: str, store_id: str) -> (int, str):
        try:
            cur = conn.cursor()
            # 查询订单详情
            cur.execute(
                "SELECT book_id, count FROM order_detail WHERE order_id = %s",
                (order_id,)
            )
            details = cur.fetchall()
            if not details:
                return 404, f"order {order_id} has no details"
            
            # 恢复库存
            for book_id, count in details:
                cur.execute(
                    "UPDATE inventory SET amount = amount + %s "
                    "WHERE store_id = %s AND book_id = %s",
                    (count, store_id, book_id)
                )
                if cur.rowcount == 0:
                    # 此处错误并非库存不足，而是库存记录不存在
                    return 520, f"inventory not found for book {book_id} in store {store_id}"
            cur.close()
            return 200, "ok"
        except Exception as e:
            return 520, f"restore inventory failed: {str(e)}"

    @staticmethod
    def update_order_status(conn, order_id: str, status: str) -> (int, str):
        """通用更新订单状态逻辑"""
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE \"order\" SET status = %s, update_time = NOW() WHERE order_id = %s",
                (status, order_id)
            )
            if cur.rowcount == 0:
                return 518, f"order {order_id} not found"
            cur.close()
            return 200, "ok"
        except psycopg2.Error as e:
            return 528, f"{str(e)}"

    @staticmethod
    def get_order_info(conn, order_id: str, expected_buyer_id: str = None) -> tuple:
        """查询订单基础信息，可选地限定买家以避免跨用户访问。"""
        cur = conn.cursor()
        query = "SELECT buyer_id, store_id, status, create_time FROM \"order\" WHERE order_id = %s"
        params = [order_id]
        if expected_buyer_id is not None:
            query += " AND buyer_id = %s"
            params.append(expected_buyer_id)

        cur.execute(query, params)
        row = cur.fetchone()
        cur.close()
        return row  # 返回 (buyer_id, store_id, status, create_time) 或 None
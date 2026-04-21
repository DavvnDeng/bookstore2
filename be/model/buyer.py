#import sqlite3 as sqlite
import uuid
import json
import logging
from be.model import db_conn
from be.model import error

import psycopg2 #替换 sqlite3

from be.utils.order_utils import OrderUtils

class Buyer(db_conn.DBConn):
    def __init__(self):
        db_conn.DBConn.__init__(self)

    def new_order(
        self, user_id: str, store_id: str, id_and_count: [(str, int)]
    ) -> (int, str, str):
        order_id = ""
        total_price = 0
        conn = self.conn
        try:
            if not self.user_id_exist(user_id):
                return error.error_non_exist_user_id(user_id) + (order_id,)
            if not self.store_id_exist(store_id):
                return error.error_non_exist_store_id(store_id) + (order_id,)
            uid = "{}_{}_{}".format(user_id, store_id, str(uuid.uuid1()))

            cur = conn.cursor()

            # 第一步：先计算总价（仅查询，不修改数据）
            for book_id, count in id_and_count:
                # 查询库存和价格
                cur.execute(
                    "SELECT T1.amount, T2.price FROM inventory T1 JOIN book T2 ON T1.book_id = T2.id "
                    "WHERE T1.store_id = %s AND T1.book_id = %s;",
                    (store_id, book_id),
                )
                row = cur.fetchone()
                if row is None:
                    return error.error_non_exist_book_id(book_id) + (order_id,)
                stock_level = row[0]
                price = row[1]
                if stock_level < count:
                    return error.error_stock_level_low(book_id) + (order_id,)
                total_price += price * count  # 累加总价

            # 第二步：插入主订单表（order）
            cur.execute(
                "INSERT INTO \"order\"(order_id, buyer_id, store_id, total_price) "
                "VALUES(%s, %s, %s, %s);",
                (uid, user_id, store_id, total_price),
            )

            # 第三步：循环插入订单详情（order_detail）和扣减库存
            for book_id, count in id_and_count:
                # 扣减库存
                cur.execute(
                    "UPDATE inventory set amount = amount - %s "
                    "WHERE store_id = %s and book_id = %s and amount >= %s; ",
                    (count, store_id, book_id, count),
                )
                if cur.rowcount == 0:
                    return error.error_stock_level_low(book_id) + (order_id,)

                # 插入订单详情（此时order已存在，order_id有效）
                cur.execute(
                    "INSERT INTO order_detail(order_id, book_id, count, each_price) "
                    "VALUES(%s, %s, %s, %s);",
                    (uid, book_id, count, price),  # price为第一步查询到的价格
                )

            cur.close()
            conn.commit()
            order_id = uid
        except psycopg2.Error as e:
            logging.error(f"SQL 错误: {str(e)} | 执行的 SQL: {cur.query}")
            conn.rollback()
            cur.close()
            return 528, f"{str(e)}", ""
        except BaseException as e:
            logging.info(f"530, {str(e)}")
            return 530, f"{str(e)}", ""

        return 200, "ok", order_id

    def payment(self, user_id: str, password: str, order_id: str) -> (int, str):
        conn = self.conn
        cur = conn.cursor()
        try:
            cur.execute(
                "SELECT order_id, buyer_id, store_id, total_price, status FROM \"order\" WHERE order_id = %s",
                (order_id,),
            )
            row = cur.fetchone()
            if row is None:
                return error.error_invalid_order_id(order_id)

            order_id = row[0]
            buyer_id = row[1]
            store_id = row[2]
            total_price = row[3]
            status = row[4]

            if buyer_id != user_id:
                return error.error_authorization_fail()
            if status != "pending":
                return error.error_order_status_error(order_id)

            # 检查买家密码和余额
            cur.execute(
                "SELECT balance, password FROM \"user\" WHERE user_id = %s;", (buyer_id,)
            )
            row = cur.fetchone()
            if row is None:
                return error.error_non_exist_user_id(buyer_id)
            balance = row[0]#买家余额
            if password != row[1]:
                return error.error_authorization_fail()

            #获取卖家ID
            cur.execute(
                "SELECT store_id, seller_id FROM store WHERE store_id = %s;",
                (store_id,),
            )
            row = cur.fetchone()
            if row is None:
                return error.error_non_exist_store_id(store_id)

            seller_id = row[1]

            if not self.user_id_exist(seller_id):
                return error.error_non_exist_user_id(seller_id)

            #判断余额是否充足
            if balance < total_price:
                return error.error_not_sufficient_funds(order_id)
            
            #更新订单状态
            cur.execute(
                "UPDATE \"order\" SET status = 'paid' WHERE order_id = %s",
                (order_id,)
            )
            cur.execute(
                "UPDATE \"order\" SET update_time = NOW() WHERE order_id = %s",
                (order_id,)
            )

            #更新买家和卖家余额，删除订单和订单详情
            cur.execute(
                "UPDATE \"user\" set balance = balance + %s WHERE user_id = %s",
                (total_price, buyer_id),
            )
            if cur.rowcount == 0:
                return error.error_not_sufficient_funds(order_id)

            cur.execute(
                "UPDATE \"user\" set balance = balance + %s WHERE user_id = %s",
                (total_price, seller_id),
            )

            if cur.rowcount == 0:
                return error.error_non_exist_user_id(seller_id)

            '''cur.execute(
                "DELETE FROM order_detail WHERE order_id = %s", (order_id,)
            )
            if cur.rowcount == 0:
                return error.error_invalid_order_id(order_id)

            cur.execute(
                "DELETE FROM \"order\" WHERE order_id = %s", (order_id,)
            )
            if cur.rowcount == 0:
                return error.error_invalid_order_id(order_id)'''

            cur.close()
            conn.commit()

        except psycopg2.Error as e:
            logging.error(f"SQL 错误: {str(e)} | 执行的 SQL: {cur.query}")#debug测试
            conn.rollback()
            return 528, "{}".format(str(e))

        except BaseException as e:
            return 530, "{}".format(str(e))

        return 200, "ok"

    def add_funds(self, user_id, password, add_value) -> (int, str):
        conn = self.conn
        try:
            cur = conn.cursor()
            #检查密码

            cur.execute(
                "SELECT password  from \"user\" where user_id=%s", (user_id,)
            )
            row = cur.fetchone()
            if row is None:
                return error.error_authorization_fail()

            if row[0] != password:
                return error.error_authorization_fail()
            #增加余额
            cur.execute(
                "UPDATE \"user\" SET balance = balance + %s WHERE user_id = %s",
                (add_value, user_id),
            )
            if cur.rowcount == 0:
                return error.error_non_exist_user_id(user_id)

            cur.close()
            conn.commit()
        except psycopg2.Error as e:
            return 528, "{}".format(str(e))
        except BaseException as e:
            return 530, "{}".format(str(e))

        return 200, "ok"
    

    #实现订单状态与查询功能的错误处理

    def cancel_order(self, user_id: str, order_id: str, token: str) -> (int, str):
        conn = self.conn
        try:
            # 新增Token校验
            cur = conn.cursor()
            cur.execute(
                "SELECT token FROM \"user\" WHERE user_id = %s",
                (user_id,)
            )
            row = cur.fetchone()
            if row is None:
                cur.close()
                return error.error_non_exist_user_id(user_id)
            if row[0] != token:
                cur.close()
                return error.error_authorization_fail()
            cur.close()

            # 1. 查询订单信息（复用通用方法）并限定归属
            order_info = OrderUtils.get_order_info(conn, order_id, expected_buyer_id=user_id)
            if order_info is None:
                # 订单存在但不属于当前用户 -> 权限失败；完全不存在 -> 未找到
                if self.order_id_exist(order_id):
                    return error.error_authorization_fail()
                return error.error_order_not_found(order_id)
            buyer_id, store_id, status, _ = order_info
            
            # 2. 权限与状态校验
            if buyer_id != user_id:
                print(f"权限校验失败：当前用户 {user_id} 尝试操作订单 {order_id}(所属用户 {buyer_id})")
                return error.error_authorization_fail()
            if status == "paid":
                return error.error_order_already_paid(order_id)
            if status == "canceled":
                return error.error_order_already_canceled(order_id)
            
            # 3. 恢复库存（复用通用方法）
            code, msg = OrderUtils.restore_inventory(conn, order_id, store_id)
            if code != 200:
                return code, msg
            
            # 4. 更新订单状态（复用通用方法）
            code, msg = OrderUtils.update_order_status(conn, order_id, "canceled")
            if code != 200:
                return code, msg
            
            conn.commit()
        except psycopg2.Error as e:
            conn.rollback()
            return 528, f"{str(e)}"
        except BaseException as e:
            return 530, f"{str(e)}"
        return 200, "ok"

    # query_orders
    def query_orders(self, user_id: str, token: str) -> (int, str, list):
        conn = self.conn
        try:
            cur = conn.cursor()

            # 步骤1：从数据库查询该用户的真实token（核心！）
            cur.execute(
                "SELECT token FROM \"user\" WHERE user_id = %s",
                (user_id,)
            )
            row = cur.fetchone()
            if row is None:
                cur.close()
                return error.error_non_exist_user_id(user_id) + ([],)
            if row[0] != token:
                cur.close()
                return error.error_authorization_fail() + ([],)  # token无效

            # 步骤4：校验通过，仅查询该用户的订单
            cur.execute(
                "SELECT order_id, store_id, total_price, status, create_time FROM \"order\" WHERE buyer_id = %s ORDER BY create_time DESC",
                (user_id,)
            )
            orders = []
            for row in cur.fetchall():
                order_id, store_id, total_price, status, create_time = row
                
                # 查询订单详情
                cur.execute(
                    "SELECT book_id, count, each_price FROM order_detail WHERE order_id = %s",
                    (order_id,)
                )
                details = [
                    {"book_id": b, "count": c, "each_price": float(p)}  # 处理Decimal
                    for b, c, p in cur.fetchall()
                ]
                
                orders.append({
                    "order_id": order_id,
                    "store_id": store_id,
                    "total_price": float(total_price),  # 处理Decimal
                    "status": status,
                    "create_time": create_time.isoformat(),
                    "details": details
                })

            cur.close()
            return 200, "ok", orders

        except psycopg2.Error as e:
            conn.rollback()
            return 528, f"{str(e)}", []
        except BaseException as e:
            return 530, f"{str(e)}", []

    def confirm_receive(self, user_id: str, order_id: str, token: str) -> (int, str):
        conn = self.conn
        try:
            cur = conn.cursor()

            # 校验 token
            cur.execute(
                "SELECT token FROM \"user\" WHERE user_id = %s",
                (user_id,),
            )
            row = cur.fetchone()
            if row is None:
                cur.close()
                return error.error_non_exist_user_id(user_id)
            if row[0] != token:
                cur.close()
                return error.error_authorization_fail()
            cur.close()

            # 获取订单信息并校验归属
            order_info = OrderUtils.get_order_info(conn, order_id, expected_buyer_id=user_id)
            if order_info is None:
                if self.order_id_exist(order_id):
                    return error.error_authorization_fail()
                return error.error_order_not_found(order_id)

            buyer_id, store_id, status, _ = order_info
            if buyer_id != user_id:
                return error.error_authorization_fail()
            if status != "shipped":
                return error.error_order_status_mismatch(order_id, "shipped", status)

            code, msg = OrderUtils.update_order_status(conn, order_id, "received")
            if code != 200:
                return code, msg

            conn.commit()
        except psycopg2.Error as e:
            conn.rollback()
            return 528, f"{str(e)}"
        except BaseException as e:
            return 530, f"{str(e)}"
        return 200, "ok"


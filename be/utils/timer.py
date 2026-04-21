import time
import threading
import psycopg2
from be.model import db_conn
from be.utils.order_utils import OrderUtils  # 导入通用工具

class OrderTimeoutChecker(threading.Thread):
    def __init__(self, interval=60, timeout=300):
        super().__init__()
        self.interval = interval
        self.timeout = timeout
        self.running = True

    def stop(self):
        self.running = False

    def run(self):
        while self.running:
            self.check_timeouts()
            time.sleep(self.interval)

    def check_timeouts(self):
        conn = None
        try:
            conn = db_conn.DBConn().conn
            cur = conn.cursor()
            
            # 查询超时未支付订单
            cur.execute("""
                SELECT order_id, store_id FROM "order" 
                WHERE status = 'pending' 
                AND create_time < NOW() - INTERVAL '%s seconds'
            """, (self.timeout,))
            
            for order_id, store_id in cur.fetchall():
                # 复用通用库存恢复方法
                code, msg = OrderUtils.restore_inventory(conn, order_id, store_id)
                if code != 200:
                    print(f"Failed to restore inventory for order {order_id}: {msg}")
                    continue
                
                # 复用通用更新订单状态方法
                code, msg = OrderUtils.update_order_status(conn, order_id, "canceled")
                if code == 200:
                    print(f"Order {order_id} canceled due to timeout")
                else:
                    print(f"Failed to cancel order {order_id}: {msg}")
            
            conn.commit()
            cur.close()
        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            print(f"Database error: {e}")
        finally:
            if conn:
                conn.close()
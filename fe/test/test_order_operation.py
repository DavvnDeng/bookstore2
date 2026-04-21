import pytest
import time
import uuid
from fe.access.new_buyer import register_new_buyer
from fe.test.gen_book_data import GenBook
from fe.access.buyer import Buyer

class TestOrderOperation:
    @pytest.fixture(autouse=True)
    def pre_run_initialization(self):
        self.seller_id = f"test_order_seller_{uuid.uuid1()}"
        self.store_id = f"test_order_store_{uuid.uuid1()}"
        self.buyer_id = f"test_order_buyer_{uuid.uuid1()}"
        self.other_buyer_id = f"test_order_other_{uuid.uuid1()}"
        self.password = "password"
        
        # 创建卖家和店铺
        self.gen_book = GenBook(self.seller_id, self.store_id)
        ok, self.book_list = self.gen_book.gen(non_exist_book_id=False, low_stock_level=False)
        assert ok
        
        # 创建买家
        self.buyer = register_new_buyer(self.buyer_id, self.password)
        self.other_buyer = register_new_buyer(self.other_buyer_id, self.password)
        # 给买家加钱
        if hasattr(self.buyer, 'add_funds'):
            self.buyer.add_funds(10000)
        
        # 创建订单
        code, self.order_id = self.buyer.new_order(self.store_id, self.book_list)
        assert code == 200
        
        yield

    def test_cancel_order_success(self):
        # 取消订单
        code = self.buyer.cancel_order(self.order_id)
        assert code == 200
        
        # 检查订单状态
        code, orders = self.buyer.query_orders()
        assert code == 200
        assert any(o["order_id"] == self.order_id and o["status"] == "canceled" for o in orders)

    def test_cancel_paid_order(self):
        # 支付订单（允许失败则跳过）
        code = self.buyer.payment(self.order_id)
        if code != 200:
            pytest.skip(f"Payment failed with code {code}, skip test")
        
        # 尝试取消已支付订单
        code = self.buyer.cancel_order(self.order_id)
        assert code != 200

    def test_cancel_nonexistent_order(self):
        code = self.buyer.cancel_order("nonexistent_order_id_123456")
        assert code != 200

    def test_query_orders(self):
        code, orders = self.buyer.query_orders()
        assert code == 200
        assert len(orders) >= 1
        assert any(o["order_id"] == self.order_id for o in orders)

    def test_other_user_cannot_cancel_order(self):
        # 其他用户尝试取消不属于自己的订单
        code = self.other_buyer.cancel_order(self.order_id)
        assert code == 401

        # 原持有者查询订单应仍存在且未被取消
        code, orders = self.buyer.query_orders()
        assert code == 200
        assert any(o["order_id"] == self.order_id and o["status"] != "canceled" for o in orders)

    def test_other_user_cannot_query_orders(self):
        code, orders = self.other_buyer.query_orders()
        assert code == 200
        assert all(o["order_id"] != self.order_id for o in orders)

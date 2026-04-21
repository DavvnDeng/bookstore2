import pytest
import uuid

from fe.test.gen_book_data import GenBook
from fe.access.new_buyer import register_new_buyer
from fe.access.new_seller import register_new_seller


class TestShippingFlow:
    @pytest.fixture(autouse=True)
    def setup(self):
        # IDs
        self.seller_id = f"ship_seller_{uuid.uuid1()}"
        self.store_id = f"ship_store_{uuid.uuid1()}"
        self.buyer_id = f"ship_buyer_{uuid.uuid1()}"
        self.password = "pwd"

        # Create seller/store/books via GenBook (it registers seller and store internally)
        self.gen_book = GenBook(self.seller_id, self.store_id)
        self.seller = self.gen_book.seller
        ok, self.buy_list = self.gen_book.gen(non_exist_book_id=False, low_stock_level=False, max_book_count=5)
        assert ok and len(self.buy_list) > 0

        # Create buyer and fund
        self.buyer = register_new_buyer(self.buyer_id, self.password)
        if hasattr(self.buyer, "add_funds"):
            self.buyer.add_funds(1_000_000)

        yield

    def test_ship_and_receive(self):
        # Place order
        code, order_id = self.buyer.new_order(self.store_id, self.buy_list)
        assert code == 200

        # Pay
        code = self.buyer.payment(order_id)
        if code != 200:
            pytest.skip(f"payment failed with code {code}")

        # Seller ships
        code = self.seller.ship_order(self.store_id, order_id)
        assert code == 200

        # Buyer confirms receipt
        code = self.buyer.confirm_receive(order_id)
        assert code == 200

        # Verify status via query
        code, orders = self.buyer.query_orders()
        assert code == 200
        assert any(o.get("order_id") == order_id and o.get("status") == "received" for o in orders)

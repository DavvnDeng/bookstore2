from flask import Blueprint
from flask import request
from flask import jsonify
from be.model.buyer import Buyer
from be.model.user import User  # 导入用户模块，用于解析token

bp_buyer = Blueprint("buyer", __name__, url_prefix="/buyer")


@bp_buyer.route("/new_order", methods=["POST"])
def new_order():
    user_id: str = request.json.get("user_id")
    store_id: str = request.json.get("store_id")
    books: [] = request.json.get("books")
    id_and_count = []
    for book in books:
        book_id = book.get("id")
        count = book.get("count")
        id_and_count.append((book_id, count))

    b = Buyer()
    code, message, order_id = b.new_order(user_id, store_id, id_and_count)
    return jsonify({"message": message, "order_id": order_id}), code


@bp_buyer.route("/payment", methods=["POST"])
def payment():
    user_id: str = request.json.get("user_id")
    order_id: str = request.json.get("order_id")
    password: str = request.json.get("password")
    b = Buyer()
    code, message = b.payment(user_id, password, order_id)
    return jsonify({"message": message}), code


@bp_buyer.route("/add_funds", methods=["POST"])
def add_funds():
    user_id = request.json.get("user_id")
    password = request.json.get("password")
    add_value = request.json.get("add_value")
    b = Buyer()
    code, message = b.add_funds(user_id, password, add_value)
    return jsonify({"message": message}), code

@bp_buyer.route("/cancel_order", methods=["POST"])
def cancel_order():
    user_id: str = request.json.get("user_id")
    order_id: str = request.json.get("order_id")
    token: str = request.headers.get("token")  # 从header获取token
    # 参数校验
    if not user_id or not order_id or not token:
        return jsonify({"message": "user_id, order_id and token are required"}), 400
    b = Buyer()
    code, message = b.cancel_order(user_id, order_id, token)
    return jsonify({"message": message}), code

@bp_buyer.route("/query_orders", methods=["POST"])
def query_orders():
    # 1. 获取请求参数（user_id从请求体/ header获取，token从header获取）
    user_id = request.json.get("user_id") or request.headers.get("user_id")
    token = request.headers.get("token")
    
    # 2. 校验参数是否存在
    if not user_id or not token:
        return jsonify({"message": "user_id and token are required"}), 400
    
    # 3. 调用业务层（包含token校验+订单查询）
    b = Buyer()
    code, message, orders = b.query_orders(user_id, token)
    
    # 4. 返回响应
    return jsonify({"message": message, "orders": orders}), code


@bp_buyer.route("/confirm_receive", methods=["POST"])
def confirm_receive():
    user_id: str = request.json.get("user_id")
    order_id: str = request.json.get("order_id")
    token: str = request.headers.get("token")

    if not user_id or not order_id or not token:
        return jsonify({"message": "user_id, order_id and token are required"}), 400

    b = Buyer()
    code, message = b.confirm_receive(user_id, order_id, token)
    return jsonify({"message": message}), code
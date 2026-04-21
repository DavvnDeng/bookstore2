error_code = {
    401: "authorization fail.",
    511: "non exist user id {}",
    512: "exist user id {}",
    513: "non exist store id {}",
    514: "exist store id {}",
    515: "non exist book id {}",
    516: "exist book id {}",
    517: "stock level low, book id {}",
    518: "invalid order id {}",
    519: "not sufficient funds, order id {}",
    520: "",
    521: "",
    522: "",
    523: "order status mismatch",
    524: "",
    525: "",
    526: "",
    527: "",
    528: "",
}


def error_non_exist_user_id(user_id):
    return 511, error_code[511].format(user_id)


def error_exist_user_id(user_id):
    return 512, error_code[512].format(user_id)


def error_non_exist_store_id(store_id):
    return 513, error_code[513].format(store_id)


def error_exist_store_id(store_id):
    return 514, error_code[514].format(store_id)


def error_non_exist_book_id(book_id):
    return 515, error_code[515].format(book_id)


def error_exist_book_id(book_id):
    return 516, error_code[516].format(book_id)


def error_stock_level_low(book_id):
    return 517, error_code[517].format(book_id)


def error_invalid_order_id(order_id):
    return 518, error_code[518].format(order_id)


def error_not_sufficient_funds(order_id):
    return 519, error_code[519].format(order_id)


def error_authorization_fail():
    return 401, error_code[401]


# 订单流程相关
def error_order_status_mismatch(order_id: str, expected_status: str, actual_status: str):
    return 523, f"order {order_id} status is {actual_status}, expected {expected_status}"


def error_and_message(code, message):
    return code, message

#实现订单状态与查询功能的错误处理
def error_order_already_paid(order_id: str) -> (int, str):
    return 403, f"order {order_id} already paid"

def error_order_already_canceled(order_id: str) -> (int, str):
    return 403, f"order {order_id} already canceled"

def error_order_not_found(order_id: str) -> (int, str):
    return 404, f"order {order_id} not found"
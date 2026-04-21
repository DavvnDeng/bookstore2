from be import serve
from be.utils.timer import OrderTimeoutChecker

# 启动订单超时检查器（每60秒检查一次，300秒超时）
checker = OrderTimeoutChecker(interval=60, timeout=300)
checker.daemon = True
checker.start()

if __name__ == "__main__":
    serve.be_run()

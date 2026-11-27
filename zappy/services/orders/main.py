import logging
import os

from zappy.common.config import SERVICE_PORTS, require_secrets
from zappy.common.http import serve
from zappy.services.orders.api import OrdersHandler


def main() -> None:
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    require_secrets()
    OrdersHandler.service.repository.initialize()
    serve(OrdersHandler, os.environ.get("ZAPPY_SERVICE_HOST", "127.0.0.1"), SERVICE_PORTS["orders"])


if __name__ == "__main__":
    main()

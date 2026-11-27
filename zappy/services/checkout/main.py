import logging
import os

from zappy.common.config import SERVICE_PORTS, require_secrets
from zappy.common.http import serve
from zappy.services.checkout.api import CheckoutHandler
from zappy.services.checkout.service import OutboxConsumer


def main() -> None:
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    require_secrets()
    consumer = OutboxConsumer()
    consumer.start()
    try:
        serve(
            CheckoutHandler,
            os.environ.get("ZAPPY_SERVICE_HOST", "127.0.0.1"),
            SERVICE_PORTS["checkout"],
        )
    finally:
        consumer.stop()


if __name__ == "__main__":
    main()

import logging
import os

from zappy.common.config import GATEWAY_PORT, require_secrets
from zappy.common.http import serve
from zappy.gateway.api import Gateway, GatewayHandler


def main() -> None:
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    require_secrets()
    GatewayHandler.gateway = Gateway()
    serve(GatewayHandler, os.environ.get("ZAPPY_GATEWAY_HOST", "127.0.0.1"), GATEWAY_PORT)


if __name__ == "__main__":
    main()

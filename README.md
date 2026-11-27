# Zappy

Zappy is a grocery storefront backed by independently runnable Python microservices. It uses only Python's standard library and supports both a local Python setup and a Docker Compose deployment behind Nginx.

## Run locally with Python

From the project directory:

```powershell
python run.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The launcher starts each service as its own process, waits for its health endpoint, starts the gateway last, and stops the group on Ctrl+C. Configuration is read from the project-root `.env` file, then existing environment variables take precedence. The `.env` file is ignored by Git.

The included `.env` contains local development secrets. Replace them with fresh random secrets before use beyond a local demo. To generate secrets in PowerShell:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Use one generated value for `ZAPPY_SECRET` and a different value for `ZAPPY_INTERNAL_SECRET`. With fixed secrets in `.env`, local accounts and sessions persist across restarts.

Set `PORT` to change the gateway port. Service ports are configurable with `ZAPPY_CATALOG_PORT`, `ZAPPY_CART_PORT`, `ZAPPY_IDENTITY_PORT`, `ZAPPY_ORDERS_PORT`, and `ZAPPY_CHECKOUT_PORT`. Downstream service URLs can be overridden with `ZAPPY_CATALOG_URL`, `ZAPPY_CART_URL`, `ZAPPY_IDENTITY_URL`, `ZAPPY_ORDERS_URL`, and `ZAPPY_CHECKOUT_URL`.

## Deploy on an Azure VM with Docker and Nginx

Use an Ubuntu Azure VM with Docker Engine and the Docker Compose plugin installed. Clone this repository onto the VM, then create a private environment file:

```bash
cp .env.example .env
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Put the generated value in `ZAPPY_SECRET`, generate a second different value for `ZAPPY_INTERNAL_SECRET`, and save `.env`. Do not commit or share this file.

Start the deployment:

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs -f nginx gateway
```

Nginx is the only container with a published port (HTTP port 80 by default); the gateway and all five services remain on a private Docker network. Open TCP 80 in the VM's Azure Network Security Group to serve HTTP. Keep the service ports `8000` and `8101`-`8105` closed to the public internet. Restrict SSH (TCP 22) to trusted source IPs.

For a public production site, point a DNS name to the VM and enable HTTPS on Nginx before collecting user credentials. Configure TLS certificates and an HTTPS listener on port 443 in `nginx/default.conf`, publish `443:443` in `docker-compose.yml`, and open TCP 443 in the Azure NSG. Alternatively, terminate TLS with an Azure Application Gateway in front of this deployment.

Each data-owning service has its own persistent Docker volume: `catalog-data`, `cart-data`, `identity-data`, and `orders-data`. They survive container replacement and `docker compose down`; **do not use `docker compose down -v`** unless you intend to delete all application data. Back up these volumes regularly. To stop the application without removing data, run `docker compose down`.

The Python image runs as a non-root user with a read-only root filesystem. Compose health checks gate service startup, and container restart policies bring services back after VM or Docker restarts. To update after pulling code, run `docker compose up --build -d`.

## Repository layout

```text
run.py                         Local multi-process launcher
Dockerfile                     Non-root Python service image
docker-compose.yml             Gateway, five services, and Nginx
nginx/default.conf             Reverse proxy to the gateway
.env.example                   Deployment configuration template
static/                        Storefront frontend
zappy/
  common/                      HTTP, service clients, database, config, auth
  gateway/                     Versioned API gateway and static-file server
  services/
    catalog/                   Product catalog and seed data
    cart/                      Per-user basket
    identity/                  Registration, password verification, JWTs
    orders/                    Order history and transactional outbox
    checkout/                  Checkout orchestration and outbox consumer
tests/                         Service/database boundary tests
```

Each service separates its API, domain/service logic, and repository. Services are stateless apart from their own persisted data and can also be started individually:

```powershell
$env:ZAPPY_SECRET = "<same-long-random-secret-for-all-services>"
$env:ZAPPY_INTERNAL_SECRET = "<different-long-random-secret-for-all-services>"
python -m zappy.services.catalog
```

Start the other service modules in separate terminals, then start `python -m zappy.gateway`. All service ports bind to localhost by default.

## Service and data boundaries

The browser talks only to the API gateway. The gateway exposes versioned `/api/v1` routes, validates signed bearer tokens, confirms users through the identity service, and authenticates internal calls with a separate shared secret. Services reject requests without that internal credential. Downstream HTTP calls have bounded timeouts and circuit breakers; catalog reads have a cached, graceful-degradation response.

| Service | Database file | Responsibility |
| --- | --- | --- |
| Catalog | `data/catalog.sqlite3` | Product and category reads |
| Cart | `data/cart.sqlite3` | User basket and quantities |
| Identity | `data/identity.sqlite3` | Accounts and salted password hashes |
| Orders | `data/orders.sqlite3` | Order records and the transactional outbox |
| Checkout | No owned database | Coordinates cart and order services |

These are separate service-owned SQLite databases for a simple local setup, not tables shared across services. Each service creates its schema on startup. Override the directory with `ZAPPY_DATA_DIR`, or configure an individual database with `ZAPPY_CATALOG_DB_PATH`, `ZAPPY_CART_DB_PATH`, `ZAPPY_IDENTITY_DB_PATH`, or `ZAPPY_ORDERS_DB_PATH`.

Checkout makes synchronous, timeout-bounded calls to the cart and order services. Creating an order and its `checkout.completed` event is one transaction in the orders database. The checkout service consumes pending outbox events asynchronously and clears the cart; events are only acknowledged after successful delivery, so failed deliveries are retried. Requests include an `Idempotency-Key` to make checkout retries safe.

The identity service hashes passwords with PBKDF2-HMAC-SHA256 and issues 24-hour HS256 bearer tokens. `ZAPPY_SECRET` signs user tokens; `ZAPPY_INTERNAL_SECRET` is a separate service-to-service credential. Use a managed secrets store and TLS for deployed environments.

SQLite is the enabled default for local development and keeps each service's data isolated. For production, use a managed database per service (such as MySQL for relational catalog, identity, cart, and order data), with migrations, backups, and service-specific credentials. A durable message broker is recommended when checkout and orders are deployed across hosts.

## API overview

| Service | Routes |
| --- | --- |
| Catalog | `GET /api/v1/catalog/products`, `GET /api/v1/catalog/categories` |
| Identity | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout` |
| Cart | `GET /api/v1/cart`, `POST /api/v1/cart/items`, `PATCH` or `DELETE /api/v1/cart/items/{product_id}` |
| Checkout | `POST /api/v1/checkout` |
| Orders | `GET /api/v1/orders`, `GET /api/v1/orders/{order_id}` |

## Validate

```powershell
python -m unittest discover -s tests
python -m py_compile run.py
```

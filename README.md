# Zappy

Zappy is a React grocery storefront backed by independently runnable Python microservices. The React frontend is built with Vite; the Python backend uses only the standard library. The project supports local development and Docker Compose deployment behind Nginx.

## Run locally

Install the frontend dependencies once:

```bash
cd frontend
npm ci
```

Start the backend services from the project root:

```bash
python run.py
```

In another terminal, start the React/Vite frontend:

```powershell
cd frontend
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). Vite proxies `/api` requests to the Python gateway on port 8000. The backend launcher starts each service as its own process, waits for health checks, and stops the group on Ctrl+C. Backend configuration is read from the root `.env` file; the file is ignored by Git.

Set `PORT` to change the gateway port. Service ports are configurable with `ZAPPY_CATALOG_PORT`, `ZAPPY_CART_PORT`, `ZAPPY_IDENTITY_PORT`, `ZAPPY_ORDERS_PORT`, and `ZAPPY_CHECKOUT_PORT`. Downstream service URLs can be overridden with `ZAPPY_CATALOG_URL`, `ZAPPY_CART_URL`, `ZAPPY_IDENTITY_URL`, `ZAPPY_ORDERS_URL`, and `ZAPPY_CHECKOUT_URL`.

## Deploy on an Azure VM with Docker and Nginx

These steps target a fresh **Ubuntu Server 24.04 LTS** Azure VM. Use at least 2 vCPUs and 4 GiB RAM to build and run the frontend and backend containers. This repository provides the application and its edge Nginx reverse proxy; you do not need to install Node.js, Python, MySQL, or a separate Nginx server on the VM.

> **HTTPS is not configured in this repository's default deployment.** It currently serves HTTP on port 80. Use that only for initial verification or behind a TLS-terminating service such as Azure Application Gateway. Configure TLS before collecting real passwords or other sensitive data.

### 1. Create and secure the Azure VM

In the Azure Portal, create an Ubuntu Server 24.04 LTS VM, assign a public IP (preferably static), and create or select a Network Security Group. Add inbound rules for:

- SSH, TCP 22, **only from your trusted IP address**.
- HTTP, TCP 80, for the initial site.

Do not open ports 8000, 8080, or 8101-8105. The Compose configuration publishes only the edge Nginx port. Add TCP 443 only after configuring TLS termination.

Connect from your computer:

```bash
ssh <vm-user>@<vm-public-ip>
```

### 2. Install Docker Engine and Compose

Run these commands in the VM's SSH session. They install Docker from Docker's official Ubuntu package repository and enable the service on VM restart:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl git openssl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo docker run --rm hello-world
sudo docker compose version
```

The commands below use `sudo docker` so you do not need to add your account to the privileged `docker` group.

### 3. Download the app and configure secrets

Clone the repository. If your repository URL or branch differs, substitute the appropriate values:

```bash
cd ~
git clone https://github.com/devtank09/Zappy.git
cd Zappy
```

Make sure the commit you intend to deploy has already been pushed to this GitHub repository; cloning on the VM does not include uncommitted changes from a developer's computer.

Create a private environment file and generate **two separate** random secrets. Copy each generated value into its matching setting in `.env` using the editor; do not put generated secrets in shell command arguments or commit the file.

```bash
cp .env.example .env
chmod 600 .env
openssl rand -hex 32
openssl rand -hex 32
nano .env
```

Use the first generated value for `ZAPPY_SECRET` and the second for `ZAPPY_INTERNAL_SECRET`. Replace both placeholders, save (`Ctrl+O`, `Enter`) and exit (`Ctrl+X`). Keep `.env` private and backed up securely; `.env` is ignored by Git. The other example settings can be left unchanged for a basic deployment.

### 4. Build and start the application

```bash
sudo docker compose config --quiet
sudo docker compose up --build -d
sudo docker compose ps
```

The first build downloads base images and builds the React frontend, so it may take several minutes. Wait until the services report healthy, then verify the gateway health endpoint and storefront from the VM:

```bash
curl --fail --show-error http://127.0.0.1/health
curl --fail --show-error --head http://127.0.0.1/
```

Open `http://<vm-public-ip>/` in a browser. If a check fails, inspect the service logs:

```bash
sudo docker compose logs --tail=100 nginx frontend gateway catalog cart identity orders checkout
```

The stack consists of the edge Nginx proxy, React frontend, API gateway, and catalog, cart, identity, orders, and checkout services. Nginx routes `/api/` and `/health` to the gateway and other requests to the frontend. Named Docker volumes persist the catalog, cart, identity, and order databases. Services other than edge Nginx are only reachable on the private Compose network.

### 5. Updates and operations

To deploy a later change from the configured branch:

```bash
cd ~/Zappy
git pull --ff-only
sudo docker compose up --build -d
sudo docker compose ps
```

To stop the app without deleting its databases:

```bash
sudo docker compose down
```

**Do not run `sudo docker compose down -v`** unless you intend to permanently delete the database volumes. Back up the named volumes regularly and keep a secure backup of `.env`. Containers use restart policies and should start again after a VM or Docker restart.

### 6. Enable HTTPS before production use

The included edge Nginx configuration has no TLS listener or certificate management. Before exposing account registration, login, or other sensitive traffic to real users, configure HTTPS termination using Azure Application Gateway or a TLS-enabled reverse proxy, update the deployment and Azure NSG for TCP 443, and verify HTTP redirects to HTTPS. Do not treat the default port-80 deployment as production-secure.

## Repository layout

```text
run.py                         Local multi-process launcher
Dockerfile                     Non-root Python service image
docker-compose.yml             React frontend, gateway, services, and Nginx
nginx/default.conf             Routes API traffic and React frontend
frontend/                       React and Vite application
.env.example                   Deployment configuration template
static/styles.css              Shared white-and-green storefront theme
zappy/
  common/                      HTTP, service clients, database, config, auth
  gateway/                     Versioned API gateway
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
cd frontend
npm run build
npm audit
```

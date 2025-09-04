
# Simple E-commerce API (DRF + JWT + Redis Cache + Channels)

This is a small, simple Django REST API that lets users register/login, browse products and categories, add items to cart, place orders, and get order status updates in real time via WebSocket.

---

## Features

- Register and login using **email + password** (JWT)
- Manage profile (`/api/auth/me/`)
- Products & Categories (admin can create/update/delete)
- Pagination (10 per page by default) and filters:
  - `?category=<id>`
  - `?min_price=10&max_price=100`
  - `?in_stock=1`
- Cart: add/update/remove, clear cart
- Place Order (stock decreases)
- Order status flow: `pending -> shipped -> delivered`
- **Redis cache** for category/product lists (1 hour). Cache clears when data changes.
- **Django Channels (WebSocket)** to notify when an order is placed or status changes.

---

## Prerequisites

- Python 3.11+
- PostgreSQL running locally
- Redis running locally

---

## Quick Start (virtualenv)

```bash
git clone <your-repo-url>  # or unzip the provided code
cd enlog_ecommerce_api

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt

---

## Database Setup (PostgreSQL)

Before running migrations, you need to create the database in PostgreSQL.

1. Log in to PostgreSQL:
   ```bash
  psql -U postgres -h 127.0.0.1 -p 5432

2.Create the database:
  ```bash
  CREATE DATABASE enlog_db;

python manage.py makemigrations
python manage.py migrate

python manage.py createsuperuser  # create admin user

python manage.py collectstatic

# Start servers (run both):
# 1) ASGI app (supports both HTTP + websockets):
uvicorn config.asgi:application --host 0.0.0.0 --port 8000 --reload
# or you can run:
# python manage.py runserver
# (runserver is fine for basic testing but daphne/uvicorn is better for websockets)

```

Open admin at `http://127.0.0.1:8000/admin/` to create categories/products (login with superuser).

---

## JWT Endpoints

- `POST /api/auth/register/`  → `{ "email": "...", "password": "...", "name": "...", "address": "...", "phone": "..." }`
- `POST /api/auth/token/` → get `access` and `refresh`
- `POST /api/auth/token/refresh/`
- `GET/PUT /api/auth/me/`

Add header: `Authorization: Bearer <access_token>` for protected endpoints.

---

## Catalog

- `GET /api/catalog/categories/`
- `POST /api/catalog/categories/` (admin)
- `GET /api/catalog/products/?category=1&min_price=10&max_price=100&in_stock=1`
- `POST /api/catalog/products/` (admin)

Pagination is enabled by default.

---

## Cart & Orders

- `GET /api/orders/cart/`
- `POST /api/orders/cart/` → `{ "product_id": 1, "quantity": 2 }`
- `PATCH /api/orders/cart/<id>/` → `{ "quantity": 3 }`
- `DELETE /api/orders/cart/<id>/`
- `POST /api/orders/cart/clear/`

- `GET /api/orders/orders/` → your order history
- `POST /api/orders/orders/place/` → places the order and clears the cart

**Admin only**:
- `POST /api/orders/orders/<id>/set_status/` → `{ "status": "shipped" }`

---

## Real-time Notifications (WebSocket)

This is kept very simple. Open a WebSocket to:

```
ws://127.0.0.1:8000/ws/orders/?user_id=<your_user_id>
```

You will receive messages like:

```json
{"message": "Order 5 placed", "status": "pending"}
{"message": "Order 5 shipped", "status": "shipped"}
```

> Note: For real apps, you'd secure this with JWT auth on the socket. Here it's minimal for testing.

---

## Notes

- Cache timeout is 1 hour. Cache is cleared when products/categories are changed.
- Stock is decreased when placing an order. If not enough stock, the request fails.
- Queries use `select_related/prefetch_related` in key places for simple optimization.

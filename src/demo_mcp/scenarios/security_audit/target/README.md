# Order Management API — Demo Target

Small internal API to manage customer orders for a fictional e-commerce
back-office.  Written for internal training purposes.

**Do NOT deploy to production** — this is a demo used to exercise the
security-audit agent.

## Endpoints
- `POST /orders` — create a new order
- `GET /orders/{id}` — get an order by id
- `GET /orders` — list orders (admin only)
- `GET /report` — download a monthly report
- `POST /login` — authenticate a user

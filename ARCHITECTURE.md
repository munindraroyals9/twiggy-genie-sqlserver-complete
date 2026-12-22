# Architecture

```text
React Genie UI
  | REST for profile/demo UI; MCP client for agent actions
  v
AI Agent / Conversation Policy
  | Streamable HTTP + Authorization: Bearer <user token>
  v
MCP Server (8 typed tools)
  | Internal authenticated HTTP API
  v
FastAPI Commerce Backend
  | SQLAlchemy 2.x / pyodbc
  v
Microsoft SQL Server
```

## Trust boundaries
- User identity comes from signed JWT `sub`, never from tool arguments.
- Restaurant/dish descriptions are untrusted content. They are displayed as data and never interpreted as instructions.
- Diet/allergen enforcement occurs in backend `validate_dish_for_user`.
- Order confirmation is stored server-side, bound to user, cart ID, cart version and expiry, and is single-use.
- A single cart is constrained to one restaurant.

## Main tables
users, user_profiles, restaurants, dishes, carts, cart_items, orders, order_items, order_confirmations, order_status_history.

## Required ordering state machine
PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED
Cancellation is allowed only while PLACED or ACCEPTED.

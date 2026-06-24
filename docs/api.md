# AGX API Documentation

## Base URL
- Development: `http://localhost:8000/api/v1`
- Production: `https://api.agx.example.com/api/v1`

## Authentication

### POST /auth/register
Create a new user account.

```json
{
  "email": "user@example.com",
  "password": "securepassword123",
  "full_name": "John Doe"
}
```

Response: `{ "access_token": "...", "refresh_token": "...", "token_type": "bearer" }`

### POST /auth/login
Authenticate and receive JWT tokens.

```json
{ "email": "user@example.com", "password": "securepassword123" }
```

### POST /auth/refresh
Refresh access token using refresh token.

```json
{ "refresh_token": "..." }
```

### GET /auth/me
Get current user profile (requires authentication).

## Vehicles

### GET /vehicles/search
Search vehicles with filters.

Query params: `make`, `model`, `min_year`, `max_year`, `min_price`, `max_price`, `fuel_type`, `max_mileage`, `location`, `sort_by`, `sort_order`, `limit`, `offset`

### GET /vehicles/{id}
Get vehicle details.

### POST /vehicles/
Create a new vehicle listing.

### PATCH /vehicles/{id}
Update vehicle details.

## Listings

### POST /listings/
Create a new listing.

### GET /listings/{id}
Get listing details with vehicle info.

### PATCH /listings/{id}
Update listing.

## AI Agents

### POST /agents/buy
Send message to Buy Agent.

```json
{
  "session_id": "session_xxx",
  "message": "I need a SUV under 50 lakhs in Kathmandu"
}
```

### POST /agents/sell
Send message to Sell Agent.

```json
{
  "session_id": "session_xxx",
  "message": "I want to sell my 2020 Toyota Fortuner"
}
```

### POST /agents/buy/ranking
Rank vehicles by preferences.

```json
{
  "vehicle_ids": ["id1", "id2"],
  "preferences": { "budget_max": 5000000, "fuel_type": "diesel" }
}
```

## WebSocket

### WS /chat/ws/{agent_type}/{session_id}

Connect to real-time AI chat.

Query param: `?token={jwt_token}`

Message format:
```json
{ "type": "message", "payload": { "content": "Hello" }, "session_id": "xxx" }
```

Response types:
- `stream_chunk`: Streaming AI response
- `typing`: Typing indicator
- `complete`: Final response with suggestions
- `error`: Error message

## Health

### GET /health
System health check.

### GET /metrics
Prometheus metrics endpoint.

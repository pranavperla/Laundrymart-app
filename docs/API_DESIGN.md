# LaundryOS - API Design

## Base URL
```
Production: https://api.laundryos.in/v1
Staging:    https://api-staging.laundryos.in/v1
Local:      http://localhost:8000/api/v1
```

## Authentication

All API requests (except auth endpoints) require a Bearer token:
```
Authorization: Bearer <jwt_token>
```

### Token Structure (JWT Payload)
```json
{
  "sub": "user_id",
  "tenant_id": "tenant_id",
  "role": "owner",
  "exp": 1234567890
}
```

---

## API Endpoints

### Authentication

#### Send OTP
```http
POST /auth/otp/send
Content-Type: application/json

{
  "phone": "+919876543210"
}
```

**Response: 200 OK**
```json
{
  "success": true,
  "message": "OTP sent successfully",
  "expires_in": 300
}
```

**Error: 429 Too Many Requests**
```json
{
  "error": "rate_limited",
  "message": "Too many OTP requests. Try again in 60 seconds."
}
```

---

#### Verify OTP
```http
POST /auth/otp/verify
Content-Type: application/json

{
  "phone": "+919876543210",
  "otp": "123456"
}
```

**Response: 200 OK**
```json
{
  "access_token": "eyJhbGci...",
  "refresh_token": "eyJhbGci...",
  "token_type": "bearer",
  "expires_in": 604800,
  "user": {
    "id": "uuid",
    "name": "Ramesh",
    "phone": "+919876543210",
    "role": "owner"
  },
  "tenant": {
    "id": "uuid",
    "name": "Sri Lakshmi Laundry"
  }
}
```

**Error: 401 Unauthorized**
```json
{
  "error": "invalid_otp",
  "message": "Invalid or expired OTP"
}
```

---

#### Refresh Token
```http
POST /auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGci..."
}
```

---

### Orders

#### List Orders
```http
GET /orders?status=ready&date=today&page=1&limit=20
Authorization: Bearer <token>
```

**Query Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| status | string | Filter by status (received, washing, ironing, ready, delivered) |
| payment | string | Filter by payment (pending, paid) |
| date | string | today, yesterday, this_week, or YYYY-MM-DD |
| search | string | Search by order ID, customer name, phone |
| page | int | Page number (default: 1) |
| limit | int | Items per page (default: 20, max: 100) |

**Response: 200 OK**
```json
{
  "data": [
    {
      "id": "uuid",
      "order_number": 1234,
      "display_id": "#1234",
      "customer": {
        "id": "uuid",
        "name": "Priya Sharma",
        "phone": "+919988776655"
      },
      "items": [
        {"name": "Shirt (W&I)", "qty": 3, "price": 30, "total": 90}
      ],
      "total_amount": 170.00,
      "status": "ready",
      "payment_status": "pending",
      "expected_ready_at": "2024-03-02T18:00:00Z",
      "created_at": "2024-03-01T10:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 45,
    "pages": 3
  },
  "summary": {
    "total_orders": 45,
    "total_amount": 6750.00,
    "pending_amount": 2100.00
  }
}
```

---

#### Get Order
```http
GET /orders/{order_id}
Authorization: Bearer <token>
```

**Response: 200 OK**
```json
{
  "id": "uuid",
  "order_number": 1234,
  "display_id": "#1234",
  "customer": {
    "id": "uuid",
    "name": "Priya Sharma",
    "phone": "+919988776655",
    "total_orders": 12
  },
  "items": [
    {"name": "Shirt (W&I)", "qty": 3, "price": 30, "total": 90},
    {"name": "Pant (W&I)", "qty": 2, "price": 40, "total": 80}
  ],
  "subtotal": 170.00,
  "discount": 0,
  "total_amount": 170.00,
  "status": "ready",
  "payment_status": "pending",
  "service_type": "wash_iron",
  "pickup_delivery": false,
  "expected_ready_at": "2024-03-02T18:00:00Z",
  "actual_ready_at": "2024-03-02T16:30:00Z",
  "notes": "Handle with care",
  "status_history": [
    {"status": "received", "at": "2024-03-01T10:30:00Z", "by": "Ramesh"},
    {"status": "washing", "at": "2024-03-01T14:00:00Z", "by": "Ramesh"},
    {"status": "ironing", "at": "2024-03-02T10:00:00Z", "by": "Raju"},
    {"status": "ready", "at": "2024-03-02T16:30:00Z", "by": "Ramesh"}
  ],
  "messages_sent": [
    {"type": "order_confirmation", "at": "2024-03-01T10:30:15Z", "status": "delivered"},
    {"type": "ready_notification", "at": "2024-03-02T16:30:30Z", "status": "delivered"}
  ],
  "created_at": "2024-03-01T10:30:00Z",
  "created_by": {"id": "uuid", "name": "Ramesh"}
}
```

---

#### Create Order
```http
POST /orders
Authorization: Bearer <token>
Content-Type: application/json

{
  "customer_phone": "+919988776655",
  "customer_name": "Priya Sharma",
  "items": [
    {"name": "Shirt (W&I)", "qty": 3, "price": 30},
    {"name": "Pant (W&I)", "qty": 2, "price": 40}
  ],
  "service_type": "wash_iron",
  "pickup_delivery": false,
  "expected_ready_at": "2024-03-02T18:00:00Z",
  "notes": "Handle with care",
  "send_whatsapp": true
}
```

**Response: 201 Created**
```json
{
  "id": "uuid",
  "order_number": 1234,
  "display_id": "#1234",
  "customer": {
    "id": "uuid",
    "name": "Priya Sharma",
    "phone": "+919988776655",
    "is_new": false
  },
  "items": [...],
  "total_amount": 170.00,
  "status": "received",
  "payment_status": "pending",
  "whatsapp_sent": true,
  "created_at": "2024-03-01T10:30:00Z"
}
```

---

#### Update Order
```http
PATCH /orders/{order_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "items": [...],
  "notes": "Updated notes",
  "expected_ready_at": "2024-03-03T12:00:00Z"
}
```

---

#### Update Order Status
```http
PATCH /orders/{order_id}/status
Authorization: Bearer <token>
Content-Type: application/json

{
  "status": "ready",
  "send_whatsapp": true
}
```

**Response: 200 OK**
```json
{
  "id": "uuid",
  "status": "ready",
  "previous_status": "ironing",
  "whatsapp_sent": true,
  "updated_at": "2024-03-02T16:30:00Z"
}
```

---

#### Bulk Status Update
```http
POST /orders/bulk/status
Authorization: Bearer <token>
Content-Type: application/json

{
  "order_ids": ["uuid1", "uuid2", "uuid3"],
  "status": "ready",
  "send_whatsapp": true
}
```

**Response: 200 OK**
```json
{
  "updated": 3,
  "failed": 0,
  "results": [
    {"id": "uuid1", "success": true, "whatsapp_sent": true},
    {"id": "uuid2", "success": true, "whatsapp_sent": true},
    {"id": "uuid3", "success": true, "whatsapp_sent": true}
  ]
}
```

---

#### Cancel Order
```http
DELETE /orders/{order_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "reason": "Customer requested cancellation",
  "notify_customer": true
}
```

---

### Customers

#### List Customers
```http
GET /customers?search=priya&page=1&limit=20
Authorization: Bearer <token>
```

**Response: 200 OK**
```json
{
  "data": [
    {
      "id": "uuid",
      "name": "Priya Sharma",
      "phone": "+919988776655",
      "total_orders": 12,
      "total_spent": 1850.00,
      "outstanding": 150.00,
      "last_order_at": "2024-03-01T10:30:00Z",
      "tags": ["regular"]
    }
  ],
  "pagination": {...}
}
```

---

#### Get Customer
```http
GET /customers/{customer_id}
Authorization: Bearer <token>
```

---

#### Search Customer by Phone
```http
GET /customers/phone/{phone}
Authorization: Bearer <token>
```

**Response: 200 OK (if found)**
```json
{
  "id": "uuid",
  "name": "Priya Sharma",
  "phone": "+919988776655",
  "total_orders": 12,
  "total_spent": 1850.00,
  "outstanding": 150.00,
  "recent_orders": [
    {"display_id": "#1234", "status": "ready", "amount": 170}
  ]
}
```

**Response: 404 Not Found**
```json
{
  "error": "not_found",
  "message": "Customer not found",
  "phone": "+919988776655"
}
```

---

#### Get Customer Orders
```http
GET /customers/{customer_id}/orders?page=1&limit=10
Authorization: Bearer <token>
```

---

### Payments

#### Generate UPI Link
```http
POST /payments/upi-link
Authorization: Bearer <token>
Content-Type: application/json

{
  "order_id": "uuid",
  "amount": 170.00
}
```

**Response: 200 OK**
```json
{
  "upi_link": "upi://pay?pa=9876543210@ybl&pn=Sri%20Lakshmi%20Laundry&am=170&tn=Order%20%231234",
  "qr_code": "data:image/png;base64,...",
  "amount": 170.00,
  "expires_at": null
}
```

---

#### Mark Order as Paid
```http
POST /payments/{order_id}/mark-paid
Authorization: Bearer <token>
Content-Type: application/json

{
  "method": "cash",
  "amount": 170.00,
  "notes": "Paid in cash"
}
```

---

#### List Pending Payments
```http
GET /payments/pending
Authorization: Bearer <token>
```

**Response: 200 OK**
```json
{
  "data": [
    {
      "order_id": "uuid",
      "display_id": "#1234",
      "customer_name": "Priya",
      "customer_phone": "+919988776655",
      "amount": 170.00,
      "order_status": "ready",
      "days_pending": 2
    }
  ],
  "total_pending": 2100.00
}
```

---

### WhatsApp

#### Send Manual Message
```http
POST /whatsapp/send
Authorization: Bearer <token>
Content-Type: application/json

{
  "customer_id": "uuid",
  "order_id": "uuid",
  "template": "ready_notification",
  "custom_message": null
}
```

---

#### Webhook (Inbound Messages)
```http
POST /webhooks/whatsapp
X-Gupshup-Signature: <signature>
Content-Type: application/json

{
  "type": "message",
  "payload": {
    "source": "919988776655",
    "type": "text",
    "payload": {
      "text": "status"
    }
  }
}
```

---

### Settings

#### Get Tenant Settings
```http
GET /settings
Authorization: Bearer <token>
```

**Response: 200 OK**
```json
{
  "tenant": {
    "name": "Sri Lakshmi Laundry",
    "phone": "+919876543210",
    "address": "123, 4th Cross, Koramangala",
    "upi_id": "9876543210@ybl"
  },
  "settings": {
    "working_hours": {"open": "07:00", "close": "21:00"},
    "default_ready_hours": 24,
    "auto_send_whatsapp": true
  },
  "price_list": [
    {"item": "Shirt (W&I)", "price": 30},
    {"item": "Pant (W&I)", "price": 40}
  ],
  "message_templates": {
    "order_confirmation": "🧺 Order #{order_id} received...",
    "ready_notification": "✅ Your clothes are ready..."
  }
}
```

---

#### Update Settings
```http
PATCH /settings
Authorization: Bearer <token>
Content-Type: application/json

{
  "settings": {
    "working_hours": {"open": "08:00", "close": "20:00"}
  },
  "price_list": [
    {"item": "Shirt (W&I)", "price": 35}
  ]
}
```

---

### Dashboard Stats

#### Get Dashboard Summary
```http
GET /dashboard/summary?period=today
Authorization: Bearer <token>
```

**Response: 200 OK**
```json
{
  "period": "today",
  "orders": {
    "total": 23,
    "received": 5,
    "in_progress": 8,
    "ready": 7,
    "delivered": 3
  },
  "revenue": {
    "total": 2450.00,
    "collected": 1800.00,
    "pending": 650.00
  },
  "customers": {
    "new": 3,
    "returning": 20
  },
  "whatsapp": {
    "sent": 45,
    "delivered": 42,
    "failed": 3
  }
}
```

---

## Error Responses

### Standard Error Format
```json
{
  "error": "error_code",
  "message": "Human readable message",
  "details": {}
}
```

### Common Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `unauthorized` | 401 | Missing or invalid token |
| `forbidden` | 403 | Insufficient permissions |
| `not_found` | 404 | Resource not found |
| `validation_error` | 422 | Invalid request data |
| `rate_limited` | 429 | Too many requests |
| `internal_error` | 500 | Server error |

---

## Rate Limits

| Endpoint | Limit |
|----------|-------|
| POST /auth/otp/send | 3 per phone per 5 minutes |
| POST /whatsapp/send | 100 per hour per tenant |
| All other endpoints | 1000 per hour per tenant |

---

## Webhooks (Outgoing)

Tenants can configure webhooks for:
- Order created
- Status changed
- Payment received

```json
{
  "event": "order.status_changed",
  "timestamp": "2024-03-02T16:30:00Z",
  "data": {
    "order_id": "uuid",
    "display_id": "#1234",
    "old_status": "ironing",
    "new_status": "ready"
  }
}
```

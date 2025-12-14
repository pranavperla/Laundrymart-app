# LaundryOS - Data Models

## Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         LAUNDRYOS DATA MODEL                         │
└─────────────────────────────────────────────────────────────────────┘

┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│   Tenant     │ 1───n   │    User      │         │ Subscription │
│              │─────────│              │         │              │
│ id           │         │ id           │    1────│ id           │
│ name         │         │ tenant_id    │◄────────│ tenant_id    │
│ phone        │         │ phone        │         │ plan         │
│ address      │         │ name         │         │ status       │
│ upi_id       │         │ role         │         │ valid_until  │
│ settings     │         │ is_active    │         └──────────────┘
└──────┬───────┘         └──────────────┘
       │
       │ 1
       │
       │ n
┌──────┴───────┐         ┌──────────────┐
│   Customer   │ 1───n   │    Order     │
│              │─────────│              │
│ id           │         │ id           │
│ tenant_id    │         │ tenant_id    │
│ phone        │         │ customer_id  │
│ name         │         │ order_number │
│ total_orders │         │ items        │
│ total_spent  │         │ total_amount │
│ balance      │         │ status       │
└──────────────┘         │ payment_st   │
                         │ ready_date   │
                         └──────┬───────┘
                                │
                    ┌───────────┼───────────┐
                    │           │           │
                    ▼           ▼           ▼
            ┌──────────┐ ┌──────────┐ ┌──────────────┐
            │ StatusLog│ │ Payment  │ │WhatsAppMessage│
            │          │ │          │ │              │
            │ order_id │ │ order_id │ │ tenant_id    │
            │ status   │ │ amount   │ │ customer_id  │
            │ changed  │ │ method   │ │ order_id     │
            │ by_user  │ │ status   │ │ direction    │
            └──────────┘ └──────────┘ │ template     │
                                      │ content      │
                                      │ status       │
                                      └──────────────┘
```

---

## Table Definitions

### 1. tenants

Represents a laundry business (multi-tenant system).

```sql
CREATE TABLE tenants (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    phone           VARCHAR(15) NOT NULL UNIQUE,
    whatsapp_phone  VARCHAR(15),  -- May differ from phone
    address         TEXT,
    city            VARCHAR(100) DEFAULT 'Bangalore',
    upi_id          VARCHAR(255),

    -- Settings stored as JSONB for flexibility
    settings        JSONB DEFAULT '{
        "working_hours": {"open": "08:00", "close": "21:00"},
        "default_ready_hours": 24,
        "auto_send_whatsapp": true,
        "currency": "INR"
    }'::jsonb,

    -- Item price list
    price_list      JSONB DEFAULT '[]'::jsonb,

    -- WhatsApp templates (customizable)
    message_templates JSONB DEFAULT '{}'::jsonb,

    is_active       BOOLEAN DEFAULT true,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_tenants_phone ON tenants(phone);
```

**Sample Data:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Sri Lakshmi Laundry",
  "phone": "+919876543210",
  "whatsapp_phone": "+919876543210",
  "address": "123, 4th Cross, Koramangala, Bangalore",
  "upi_id": "9876543210@ybl",
  "settings": {
    "working_hours": {"open": "07:00", "close": "21:00"},
    "default_ready_hours": 24,
    "auto_send_whatsapp": true
  },
  "price_list": [
    {"item": "Shirt (Wash & Iron)", "price": 30},
    {"item": "Shirt (Iron only)", "price": 15},
    {"item": "Pant (Wash & Iron)", "price": 40}
  ]
}
```

---

### 2. users

Staff/owner accounts for dashboard access.

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    phone           VARCHAR(15) NOT NULL,
    name            VARCHAR(255),
    role            VARCHAR(20) DEFAULT 'staff' CHECK (role IN ('owner', 'staff')),

    -- Permissions (expandable)
    permissions     JSONB DEFAULT '{
        "can_create_orders": true,
        "can_update_status": true,
        "can_view_payments": false,
        "can_edit_settings": false
    }'::jsonb,

    is_active       BOOLEAN DEFAULT true,
    last_login_at   TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(tenant_id, phone)
);

CREATE INDEX idx_users_tenant ON users(tenant_id);
CREATE INDEX idx_users_phone ON users(phone);
```

**Roles & Permissions:**
```
OWNER:
- can_create_orders: true
- can_update_status: true
- can_view_payments: true
- can_edit_settings: true
- can_manage_users: true
- can_delete_orders: true

STAFF:
- can_create_orders: true
- can_update_status: true
- can_view_payments: false
- can_edit_settings: false
- can_manage_users: false
- can_delete_orders: false
```

---

### 3. customers

End customers of the laundry (auto-created on first order).

```sql
CREATE TABLE customers (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    phone           VARCHAR(15) NOT NULL,
    name            VARCHAR(255),

    -- Computed stats (updated via triggers)
    total_orders    INTEGER DEFAULT 0,
    total_spent     DECIMAL(10, 2) DEFAULT 0,
    outstanding     DECIMAL(10, 2) DEFAULT 0,

    -- Metadata
    notes           TEXT,
    tags            VARCHAR(50)[] DEFAULT '{}',

    first_order_at  TIMESTAMP WITH TIME ZONE,
    last_order_at   TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(tenant_id, phone)
);

CREATE INDEX idx_customers_tenant ON customers(tenant_id);
CREATE INDEX idx_customers_phone ON customers(tenant_id, phone);
CREATE INDEX idx_customers_name ON customers(tenant_id, name);
```

**Sample Data:**
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
  "phone": "+919988776655",
  "name": "Priya Sharma",
  "total_orders": 12,
  "total_spent": 1850.00,
  "outstanding": 150.00,
  "tags": ["regular", "corporate"],
  "first_order_at": "2024-01-15T10:30:00Z",
  "last_order_at": "2024-03-01T18:45:00Z"
}
```

---

### 4. orders

Core order entity with items stored as JSONB.

```sql
CREATE TYPE order_status AS ENUM (
    'received',
    'washing',
    'ironing',
    'ready',
    'delivered',
    'cancelled'
);

CREATE TYPE payment_status AS ENUM (
    'pending',
    'paid_upi',
    'paid_cash',
    'partial'
);

CREATE TABLE orders (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id           UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    customer_id         UUID NOT NULL REFERENCES customers(id),

    -- Human-readable order number (per tenant)
    order_number        INTEGER NOT NULL,
    display_id          VARCHAR(20) GENERATED ALWAYS AS (
        '#' || LPAD(order_number::text, 4, '0')
    ) STORED,

    -- Order items as JSONB array
    items               JSONB NOT NULL DEFAULT '[]'::jsonb,
    /*
    items: [
        {"name": "Shirt (W&I)", "qty": 3, "price": 30, "total": 90},
        {"name": "Pant (W&I)", "qty": 2, "price": 40, "total": 80}
    ]
    */

    -- Pricing
    subtotal            DECIMAL(10, 2) NOT NULL,
    discount            DECIMAL(10, 2) DEFAULT 0,
    total_amount        DECIMAL(10, 2) NOT NULL,

    -- Status
    status              order_status DEFAULT 'received',
    payment_status      payment_status DEFAULT 'pending',

    -- Service details
    service_type        VARCHAR(20) DEFAULT 'wash_iron'
                        CHECK (service_type IN ('wash_iron', 'iron_only', 'dry_clean')),
    pickup_delivery     BOOLEAN DEFAULT false,

    -- Dates
    expected_ready_at   TIMESTAMP WITH TIME ZONE,
    actual_ready_at     TIMESTAMP WITH TIME ZONE,
    delivered_at        TIMESTAMP WITH TIME ZONE,

    -- Notes
    notes               TEXT,
    internal_notes      TEXT,  -- Not visible to customer

    -- Metadata
    created_by          UUID REFERENCES users(id),
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at          TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(tenant_id, order_number)
);

-- Auto-increment order_number per tenant
CREATE OR REPLACE FUNCTION generate_order_number()
RETURNS TRIGGER AS $$
BEGIN
    SELECT COALESCE(MAX(order_number), 0) + 1
    INTO NEW.order_number
    FROM orders
    WHERE tenant_id = NEW.tenant_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_order_number
BEFORE INSERT ON orders
FOR EACH ROW
EXECUTE FUNCTION generate_order_number();

-- Indexes
CREATE INDEX idx_orders_tenant ON orders(tenant_id);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_status ON orders(tenant_id, status);
CREATE INDEX idx_orders_created ON orders(tenant_id, created_at DESC);
CREATE INDEX idx_orders_number ON orders(tenant_id, order_number);
```

**Sample Data:**
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440002",
  "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
  "customer_id": "660e8400-e29b-41d4-a716-446655440001",
  "order_number": 1234,
  "display_id": "#1234",
  "items": [
    {"name": "Shirt (Wash & Iron)", "qty": 3, "price": 30, "total": 90},
    {"name": "Pant (Wash & Iron)", "qty": 2, "price": 40, "total": 80}
  ],
  "subtotal": 170.00,
  "discount": 0,
  "total_amount": 170.00,
  "status": "ready",
  "payment_status": "pending",
  "service_type": "wash_iron",
  "pickup_delivery": false,
  "expected_ready_at": "2024-03-02T18:00:00Z",
  "actual_ready_at": "2024-03-02T16:30:00Z"
}
```

---

### 5. order_status_logs

Audit trail for order status changes.

```sql
CREATE TABLE order_status_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id        UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,

    old_status      order_status,
    new_status      order_status NOT NULL,

    changed_by      UUID REFERENCES users(id),
    notes           TEXT,

    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_status_logs_order ON order_status_logs(order_id);
CREATE INDEX idx_status_logs_created ON order_status_logs(created_at);
```

---

### 6. payments

Payment records and tracking.

```sql
CREATE TYPE payment_method AS ENUM ('upi', 'cash', 'card', 'other');

CREATE TABLE payments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    order_id        UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,

    amount          DECIMAL(10, 2) NOT NULL,
    method          payment_method NOT NULL,

    -- UPI specific
    upi_link        TEXT,
    upi_txn_id      VARCHAR(100),

    -- Status
    status          VARCHAR(20) DEFAULT 'pending'
                    CHECK (status IN ('pending', 'completed', 'failed', 'refunded')),

    -- Metadata
    notes           TEXT,
    recorded_by     UUID REFERENCES users(id),

    paid_at         TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_payments_tenant ON payments(tenant_id);
CREATE INDEX idx_payments_order ON payments(order_id);
CREATE INDEX idx_payments_status ON payments(tenant_id, status);
```

---

### 7. whatsapp_messages

Log of all WhatsApp messages (outbound and inbound).

```sql
CREATE TYPE message_direction AS ENUM ('outbound', 'inbound');
CREATE TYPE message_status AS ENUM ('pending', 'sent', 'delivered', 'read', 'failed');

CREATE TABLE whatsapp_messages (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id           UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    customer_id         UUID REFERENCES customers(id),
    order_id            UUID REFERENCES orders(id),

    direction           message_direction NOT NULL,

    -- Content
    template_name       VARCHAR(100),  -- For outbound template messages
    template_params     JSONB,         -- Template variable values
    content             TEXT NOT NULL, -- Actual message content

    -- Phone numbers
    from_phone          VARCHAR(15) NOT NULL,
    to_phone            VARCHAR(15) NOT NULL,

    -- Delivery status
    status              message_status DEFAULT 'pending',
    provider_message_id VARCHAR(255),  -- Gupshup/Twilio message ID

    -- Error tracking
    error_code          VARCHAR(50),
    error_message       TEXT,

    sent_at             TIMESTAMP WITH TIME ZONE,
    delivered_at        TIMESTAMP WITH TIME ZONE,
    read_at             TIMESTAMP WITH TIME ZONE,
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_wa_messages_tenant ON whatsapp_messages(tenant_id);
CREATE INDEX idx_wa_messages_customer ON whatsapp_messages(customer_id);
CREATE INDEX idx_wa_messages_order ON whatsapp_messages(order_id);
CREATE INDEX idx_wa_messages_status ON whatsapp_messages(status);
```

---

### 8. subscriptions

Tenant subscription and billing.

```sql
CREATE TYPE subscription_plan AS ENUM ('basic', 'pro', 'business', 'trial');
CREATE TYPE subscription_status AS ENUM ('active', 'expired', 'cancelled', 'suspended');

CREATE TABLE subscriptions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,

    plan            subscription_plan DEFAULT 'trial',
    status          subscription_status DEFAULT 'active',

    -- Pricing
    monthly_price   DECIMAL(10, 2),

    -- Limits
    whatsapp_limit  INTEGER DEFAULT 500,  -- Monthly messages
    user_limit      INTEGER DEFAULT 1,

    -- Usage tracking
    whatsapp_used   INTEGER DEFAULT 0,

    -- Dates
    started_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    valid_until     TIMESTAMP WITH TIME ZONE,
    cancelled_at    TIMESTAMP WITH TIME ZONE,

    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_subscriptions_tenant ON subscriptions(tenant_id);
CREATE INDEX idx_subscriptions_status ON subscriptions(status);
```

---

### 9. otp_requests

OTP tracking for authentication.

```sql
CREATE TABLE otp_requests (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    phone           VARCHAR(15) NOT NULL,
    otp_code        VARCHAR(6) NOT NULL,
    purpose         VARCHAR(20) DEFAULT 'login' CHECK (purpose IN ('login', 'verify')),

    attempts        INTEGER DEFAULT 0,
    is_used         BOOLEAN DEFAULT false,

    expires_at      TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_otp_phone ON otp_requests(phone);
CREATE INDEX idx_otp_expires ON otp_requests(expires_at);
```

---

## Triggers & Functions

### Update Customer Stats on Order Changes

```sql
CREATE OR REPLACE FUNCTION update_customer_stats()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE customers
    SET
        total_orders = (
            SELECT COUNT(*) FROM orders
            WHERE customer_id = NEW.customer_id
            AND status != 'cancelled'
        ),
        total_spent = (
            SELECT COALESCE(SUM(total_amount), 0) FROM orders
            WHERE customer_id = NEW.customer_id
            AND status = 'delivered'
            AND payment_status IN ('paid_upi', 'paid_cash')
        ),
        outstanding = (
            SELECT COALESCE(SUM(total_amount), 0) FROM orders
            WHERE customer_id = NEW.customer_id
            AND status != 'cancelled'
            AND payment_status = 'pending'
        ),
        last_order_at = NOW(),
        first_order_at = COALESCE(first_order_at, NOW()),
        updated_at = NOW()
    WHERE id = NEW.customer_id;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_customer_stats
AFTER INSERT OR UPDATE ON orders
FOR EACH ROW
EXECUTE FUNCTION update_customer_stats();
```

### Auto-update updated_at

```sql
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_updated_at
BEFORE UPDATE ON tenants
FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- Apply to all tables with updated_at
CREATE TRIGGER set_updated_at
BEFORE UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER set_updated_at
BEFORE UPDATE ON customers
FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER set_updated_at
BEFORE UPDATE ON orders
FOR EACH ROW EXECUTE FUNCTION update_timestamp();
```

---

## Sample Queries

### Get Today's Orders for a Tenant
```sql
SELECT
    o.display_id,
    c.name as customer_name,
    c.phone as customer_phone,
    o.items,
    o.total_amount,
    o.status,
    o.payment_status,
    o.expected_ready_at
FROM orders o
JOIN customers c ON o.customer_id = c.id
WHERE o.tenant_id = $1
AND o.created_at >= CURRENT_DATE
AND o.created_at < CURRENT_DATE + INTERVAL '1 day'
ORDER BY o.created_at DESC;
```

### Get Pending Payments
```sql
SELECT
    o.display_id,
    c.name,
    c.phone,
    o.total_amount,
    o.status,
    o.created_at
FROM orders o
JOIN customers c ON o.customer_id = c.id
WHERE o.tenant_id = $1
AND o.payment_status = 'pending'
AND o.status != 'cancelled'
ORDER BY o.created_at DESC;
```

### Customer Order History
```sql
SELECT
    o.display_id,
    o.items,
    o.total_amount,
    o.status,
    o.payment_status,
    o.created_at,
    o.delivered_at
FROM orders o
WHERE o.customer_id = $1
ORDER BY o.created_at DESC
LIMIT 20;
```

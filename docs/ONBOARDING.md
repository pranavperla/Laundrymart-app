# Laundry Onboarding Guide

This guide explains how to onboard a new laundry to LaundryOS without any code changes.

## Overview

Each laundry is configured via a **YAML config file**. All business rules, pricing, messaging, and operational settings are defined in this file.

**To onboard a new laundry:**
1. Create a YAML config file
2. Add a database record (tenant)
3. Done - zero code changes required

---

## Step 1: Create Config File

### File Location

Place config files in:
```
/app/configs/laundries/<laundry_id>.yaml
```

### File Naming

The filename should match the `laundry_id` in the config:
- `freshfold_indiranagar.yaml` → `laundry_id: "freshfold_indiranagar"`
- `cleanex_btm.yaml` → `laundry_id: "cleanex_btm"`

### Minimal Config

Here's the minimum required config:

```yaml
laundry_id: "my_laundry"
name: "My Laundry Name"
phone: "+919876543210"

branding:
  display_name: "My Laundry"

# Everything else uses defaults
```

### Full Config Template

See `configs/laundries/freshfold_indiranagar.yaml` for a complete example.

---

## Step 2: Config Sections

### Identity (Required)

```yaml
laundry_id: "unique_id"      # Unique identifier (no spaces)
name: "Full Business Name"    # Legal/display name
phone: "+919876543210"        # Primary phone (with country code)
whatsapp_phone: "+919876543210"  # WhatsApp number (optional)
address: "Full address"
city: "Bangalore"
```

### Branding

```yaml
branding:
  display_name: "Short Name"  # Used in messages
  logo_url: "https://..."     # Optional logo URL
  tagline: "Your tagline"     # Optional
```

### Operations

```yaml
operations:
  working_days: [mon, tue, wed, thu, fri, sat]  # Days open
  working_hours:
    start: "08:00"
    end: "21:00"
  slot_duration_minutes: 180     # Time slot size
  default_ready_hours: 24        # When orders are ready
  accepts_walkins: true          # Accept walk-in customers
  accepts_phone_orders: true     # Accept phone orders
  accepts_whatsapp_orders: true  # Accept WhatsApp orders
  accepts_pickup_delivery: false # Offer pickup/delivery
  max_orders_per_day: 100        # Daily capacity
  max_orders_per_slot: 15        # Per-slot capacity
```

### Pricing

```yaml
pricing:
  currency: "INR"
  minimum_order_amount: 100      # Minimum order value
  delivery_fee: 30               # Delivery charge
  express_surcharge_percent: 50  # Express premium %
  items:
    shirt_wash_iron:
      price: 30
      unit: "piece"
      description: "Shirt (Wash & Iron)"
      service_types: ["wash_iron"]
    # Add more items...
```

### Service Area

```yaml
# Option 1: No restrictions
service_area:
  type: "unlimited"

# Option 2: By pincode
service_area:
  type: "pincode"
  allowed_pincodes:
    - "560001"
    - "560002"

# Option 3: By radius
service_area:
  type: "radius"
  radius_km: 5
  center_lat: 12.9716
  center_lng: 77.5946

# Option 4: Manual areas
service_area:
  type: "manual"
  allowed_areas:
    - "Indiranagar"
    - "Koramangala"
```

### Messaging

```yaml
messaging:
  language: "en"
  auto_send_whatsapp: true
  include_payment_link: true
  templates:
    order_pending: "Request received for #{order_id}..."
    order_confirmed: "Order #{order_id} confirmed..."
    order_rejected: "Sorry, we can't accept #{order_id}..."
    ready_notification: "Order #{order_id} is ready..."
```

**Template Variables:**
- `{order_id}` - Order number
- `{amount}` - Order amount with currency
- `{ready_date}` - Expected ready date
- `{laundry_name}` - Display name
- `{phone}` - Laundry phone
- `{address}` - Laundry address
- `{payment_link}` - UPI payment link
- `{rejection_reason}` - Why order was rejected

### Payments

```yaml
payments:
  methods: ["cash", "upi"]
  upi_id: "laundry@upi"
  upi_merchant_name: "Laundry Name"
```

### Responsiveness

```yaml
responsiveness:
  owner_response_timeout_minutes: 15  # Time to respond
  escalation_enabled: true            # Enable escalation
  escalation_sms_after_minutes: 30    # When to escalate
```

### Limits

```yaml
limits:
  max_items_per_order: 50
  max_messages_per_day: 100
  max_pending_orders: 50
```

---

## Step 3: Validate Config

Before going live, validate the config:

```bash
# Validate single file
python -m app.config.cli validate configs/laundries/my_laundry.yaml

# Validate all configs
python -m app.config.cli validate

# List all configs
python -m app.config.cli list
```

---

## Step 4: Add Database Record

Create a tenant record with matching `laundry_id`:

```sql
INSERT INTO tenants (id, name, phone, is_active, created_at)
VALUES (
  'uuid-matching-laundry-id',
  'My Laundry Name',
  '+919876543210',
  true,
  NOW()
);
```

Or via API:
```bash
curl -X POST /api/admin/tenants \
  -d '{"laundry_id": "my_laundry", "name": "My Laundry"}'
```

---

## Step 5: Test

1. **Create test order** via dashboard or API
2. **Verify WhatsApp messages** use correct templates
3. **Check pricing** matches config
4. **Test service area** validation
5. **Confirm working hours** are correct

---

## Config Priority

When loading config, the system checks:

1. **YAML file** (highest priority)
2. **Database settings** (fallback)
3. **Default values** (ultimate fallback)

This allows gradual migration from DB to YAML configs.

---

## Hot Reload

Configs are cached for 5 minutes. To force reload:

```python
from app.config import get_config_loader
loader = get_config_loader()
loader.reload_config("laundry_id")
# or
loader.reload_all()
```

---

## Checklist for New Laundry

- [ ] Create YAML config file
- [ ] Set `laundry_id` and `name`
- [ ] Add phone numbers
- [ ] Configure pricing items
- [ ] Set working hours and days
- [ ] Define service area (if needed)
- [ ] Customize message templates (optional)
- [ ] Set UPI ID for payments
- [ ] Validate config with CLI
- [ ] Create tenant DB record
- [ ] Test order flow
- [ ] Go live!

---

## Troubleshooting

### Config not loading
- Check filename matches `laundry_id`
- Verify YAML syntax (use validator)
- Check file permissions

### Messages not customized
- Ensure `messaging.templates` section exists
- Check template variable names

### Pricing wrong
- Verify `pricing.items` keys match order items
- Check `price` is a number, not string

### Service area not working
- Confirm `service_area.type` is set correctly
- Check pincodes/areas are in list

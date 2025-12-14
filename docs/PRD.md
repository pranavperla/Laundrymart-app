# LaundryOS - Product Requirements Document

## Executive Summary

LaundryOS is a WhatsApp-first SaaS platform designed for small and mid-sized independent laundry businesses in India. The system automates customer communication, streamlines order management, and simplifies payment tracking—all without requiring customers to download any app.

**Target Launch:** 60 days
**Target Market:** Independent laundry marts in Bangalore (expandable to Tier 1 cities)
**Pricing:** ₹499-₹2,999/month

---

## Problem Statement

### Owner Pain Points
1. **Missed calls during peak hours** - Owner is washing/ironing, misses 5-10 calls/day
2. **Repetitive questions** - "Is my order ready?" calls consume 30+ mins daily
3. **Manual tracking** - Paper registers, WhatsApp searches for old orders
4. **Payment follow-ups** - Awkward reminder calls for pending payments
5. **No-shows** - Customers forget pickup, clothes pile up

### Current Workarounds
- Paper register + memory
- Personal WhatsApp (unorganized)
- Missed revenue from forgotten orders
- Owner burnout

---

## Solution

A simple web dashboard + WhatsApp automation that:
1. Creates orders in 30 seconds
2. Auto-sends status updates via WhatsApp
3. Generates UPI payment links
4. Sends smart reminders
5. Keeps complete order history

---

## Users & Personas

### Primary: Laundry Owner (Ramesh, 42)
- Runs "Sri Lakshmi Laundry" in Koramangala
- 30-50 orders/day
- Works 7am-9pm
- Uses WhatsApp + PhonePe daily
- No computer skills, smartphone-only
- Peak stress: 8-10am, 6-8pm

### Secondary: Helper (Raju, 28)
- Handles washing/ironing
- Can mark orders as "Ready"
- Should not see payment details
- Needs simplest possible interface

### End Customer (Priya, 32)
- IT professional, busy schedule
- Drops clothes on way to work
- Wants updates without calling
- Pays via UPI
- **Never downloads an app**

---

## Product Principles

| DO | DON'T |
|----|-------|
| WhatsApp as primary channel | Build a customer app |
| Simple, large buttons | Complex dashboards |
| Solve real daily problems | Add AI for marketing |
| Work offline-first | Require constant internet |
| Support UPI payments | Build payment gateway |

---

## Feature Requirements

### P0 - Must Have (MVP)

#### 1. Order Management
```
Create Order:
- Customer phone (required)
- Customer name (auto-fill if repeat)
- Items: Shirt, Pant, Saree, Bedsheet, etc.
- Quantity per item
- Total amount
- Service type: Wash/Iron/Both
- Pickup/Delivery: Yes/No
- Expected ready date

Status Flow:
Received → Washing → Ironing → Ready → Delivered

Actions:
- Quick status update (one tap)
- Edit order
- Cancel order
- Mark as paid
```

#### 2. WhatsApp Automation
```
Triggers:
- Order created → Confirmation message
- Status changed → Update message
- Order ready → Pickup reminder
- Payment pending (24h) → Payment reminder
- Order not picked (48h) → Final reminder

Message Format:
- Short (< 160 chars ideal)
- Include order ID
- Include amount if relevant
- Include action link (payment/status)
```

#### 3. Customer Database
```
Auto-captured:
- Phone number (primary key)
- Name
- Order history
- Total spent
- Outstanding balance

Display:
- Repeat customer badge
- Last order date
- Quick "create order" from customer
```

#### 4. Payments
```
- Generate UPI payment link (amount pre-filled)
- Track: Pending / Paid / Cash
- Manual override for cash
- Daily payment summary
- Outstanding list
```

#### 5. Owner Dashboard
```
Screens:
1. Today's Orders (default view)
2. Create Order
3. All Orders (search/filter)
4. Customers
5. Payments
6. Settings

Design:
- Mobile-first (90% usage on phone)
- Large touch targets
- Maximum 3 taps for any action
- Works on 4G connection
```

### P1 - Should Have (Month 2)

- Multi-user access (owner + helper roles)
- Daily summary WhatsApp to owner
- Bulk status update
- Order tags (Express, Delicate)
- Basic reports (daily/weekly revenue)

### P2 - Nice to Have (Month 3+)

- AI call assistant (answer FAQs)
- Delivery partner assignment
- Inventory tracking (detergent, etc.)
- Multi-branch support

---

## User Flows

### Flow 1: Walk-in Order (90% of cases)

```
Customer walks in with clothes
         ↓
Owner opens LaundryOS on phone
         ↓
Taps "New Order"
         ↓
Enters/selects customer phone
         ↓
Name auto-fills (if repeat customer)
         ↓
Selects items: 3 Shirts, 2 Pants
         ↓
Amount auto-calculates: ₹150
         ↓
Taps "Create Order"
         ↓
Customer gets WhatsApp:
"Hi! Your laundry order #1234 received.
3 Shirts, 2 Pants - ₹150
Ready by: Tomorrow 6 PM
Track: link"
         ↓
Owner tags clothes with #1234
```

**Time: < 45 seconds**

### Flow 2: Status Update

```
Owner finishes ironing batch
         ↓
Opens "Today's Orders"
         ↓
Selects multiple orders
         ↓
Taps "Mark Ready"
         ↓
All customers get WhatsApp:
"Your order #1234 is ready for pickup!
Amount: ₹150
Pay: upi://pay?..."
```

**Time: < 15 seconds for 5 orders**

### Flow 3: Customer Inquiry (Current)
```
Customer: Calls → Owner stops work →
Searches register → "Ready sir, ₹150" →
Hangs up → Resumes work

Time: 2-3 minutes
Interruption: High
```

### Flow 3: Customer Inquiry (With LaundryOS)
```
Customer: Sends "status" on WhatsApp
         ↓
Auto-reply: "Order #1234: Ready for pickup.
Amount due: ₹150. Pay: [link]"

Owner involvement: ZERO
```

### Flow 4: Payment Collection

```
Order ready, customer arriving
         ↓
Customer clicks payment link in WhatsApp
         ↓
PhonePe/GPay opens with amount
         ↓
Pays ₹150
         ↓
LaundryOS marks as Paid
         ↓
Owner sees green "Paid" badge
         ↓
Hands over clothes confidently
```

---

## WhatsApp Message Templates

### Order Confirmation
```
🧺 Order Received - #{order_id}

Items: {item_list}
Amount: ₹{amount}
Ready by: {ready_date}

Track status anytime - reply STATUS
Questions? Reply here.

- {laundry_name}
```

### Status Update
```
📦 Order #{order_id} Update

Status: {status} ✓

{status_message}

- {laundry_name}
```

### Ready for Pickup
```
✅ Your clothes are ready!

Order: #{order_id}
Amount: ₹{amount}

📍 Pickup from: {address}
⏰ Open: {hours}

💳 Pay now: {payment_link}

- {laundry_name}
```

### Payment Reminder
```
🔔 Gentle reminder

Order #{order_id} - ₹{amount} pending

💳 Pay: {payment_link}

Pickup before {deadline_date} please.

- {laundry_name}
```

### Final Pickup Reminder
```
⚠️ Your order is waiting

#{order_id} ready since {ready_date}

Please collect soon. We have limited space.

📍 {address}
📞 {phone}

- {laundry_name}
```

---

## Data Model Overview

```
Tenant (Laundry Business)
├── name, phone, address
├── whatsapp_number
├── upi_id
├── settings (templates, hours)
└── subscription_plan

User (Owner/Staff)
├── tenant_id
├── phone, name
├── role (owner/staff)
└── permissions

Customer
├── tenant_id
├── phone (unique per tenant)
├── name
├── total_orders, total_spent
└── created_at

Order
├── tenant_id, customer_id
├── order_number (display: #1234)
├── items (JSON)
├── total_amount
├── status
├── payment_status
├── pickup_delivery
├── expected_ready_date
├── actual_ready_date
└── timestamps

OrderStatusLog
├── order_id
├── old_status, new_status
├── changed_by
└── timestamp

Payment
├── order_id
├── amount
├── method (upi/cash)
├── status
├── upi_transaction_id
└── timestamp

WhatsAppMessage
├── tenant_id, customer_id, order_id
├── direction (inbound/outbound)
├── template_type
├── content
├── status (sent/delivered/read/failed)
└── timestamp
```

---

## Technical Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     LAUNDRYOS ARCHITECTURE                   │
└─────────────────────────────────────────────────────────────┘

┌──────────────┐     ┌──────────────┐     ┌──────────────────┐
│   Owner      │     │   Customer   │     │  WhatsApp Cloud  │
│  Dashboard   │     │  (WhatsApp)  │     │      API         │
│   (React)    │     │              │     │  (via Gupshup)   │
└──────┬───────┘     └──────┬───────┘     └────────┬─────────┘
       │                    │                      │
       │ HTTPS              │                      │
       ▼                    ▼                      ▼
┌─────────────────────────────────────────────────────────────┐
│                     API GATEWAY / NGINX                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Orders    │  │  Customers  │  │  WhatsApp Service   │  │
│  │   Service   │  │   Service   │  │  (send/receive)     │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  Payments   │  │    Auth     │  │   Background Jobs   │  │
│  │   Service   │  │   Service   │  │   (reminders)       │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
      ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
      │  PostgreSQL  │ │    Redis     │ │   Celery     │
      │  (Primary)   │ │   (Cache)    │ │  (Jobs)      │
      └──────────────┘ └──────────────┘ └──────────────┘
```

---

## API Design Overview

### Authentication
```
POST /api/auth/send-otp     # Send OTP to phone
POST /api/auth/verify-otp   # Verify & get token
POST /api/auth/refresh      # Refresh token
```

### Orders
```
GET    /api/orders                    # List orders (filters)
POST   /api/orders                    # Create order
GET    /api/orders/{id}               # Get order details
PATCH  /api/orders/{id}               # Update order
PATCH  /api/orders/{id}/status        # Update status
DELETE /api/orders/{id}               # Cancel order
POST   /api/orders/bulk-status        # Bulk status update
```

### Customers
```
GET    /api/customers                 # List customers
POST   /api/customers                 # Create customer
GET    /api/customers/{phone}         # Get by phone
GET    /api/customers/{id}/orders     # Customer's orders
```

### Payments
```
POST   /api/payments/generate-link    # Generate UPI link
POST   /api/payments/{order_id}/mark-paid  # Mark as paid
GET    /api/payments/pending          # Pending payments
```

### WhatsApp Webhook
```
POST   /api/webhooks/whatsapp         # Receive messages
```

### Settings
```
GET    /api/settings                  # Get tenant settings
PATCH  /api/settings                  # Update settings
```

---

## Success Metrics

### Week 1 (Pilot)
- 5 laundry owners onboarded
- 50+ orders created
- 80%+ WhatsApp delivery rate

### Month 1
- 20 paying customers
- < 2 min average order creation
- 50% reduction in status inquiry calls (self-reported)

### Month 3
- 100 paying customers
- ₹1L MRR
- < 5% churn rate

---

## Pricing Strategy

### Basic Plan - ₹499/month
- Unlimited orders
- WhatsApp automation (500 msgs/month)
- UPI payment links
- 1 user

### Pro Plan - ₹999/month
- Everything in Basic
- 2000 WhatsApp msgs/month
- 3 users
- Basic reports
- Priority support

### Business Plan - ₹2,499/month
- Everything in Pro
- Unlimited WhatsApp
- AI call assistant (when available)
- Multi-branch (up to 3)
- Dedicated support

### Overage
- Additional WhatsApp: ₹0.50/message
- Additional users: ₹199/user/month

---

## Go-to-Market

### Phase 1: Pilot (Week 1-2)
- 5 laundries in Koramangala
- Free usage, daily feedback
- Fix critical bugs

### Phase 2: Soft Launch (Week 3-4)
- 20 laundries in South Bangalore
- ₹299/month intro pricing
- Referral: 1 month free

### Phase 3: Public Launch (Month 2)
- Full pricing
- Google/Facebook ads
- Laundry association partnerships

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| WhatsApp API cost | High | Optimize message batching, offer SMS fallback |
| Owner adoption | High | In-person onboarding, video tutorials in Kannada |
| Payment tracking fails | Medium | Manual override always available |
| Competition (GetSwipe, etc.) | Medium | Focus on simplicity, local support |

---

## Timeline

### Week 1-2: Foundation
- [ ] Database schema
- [ ] Auth system
- [ ] Basic CRUD APIs

### Week 3-4: Core Features
- [ ] Order management
- [ ] WhatsApp integration
- [ ] Dashboard MVP

### Week 5-6: Polish
- [ ] Payment integration
- [ ] Background jobs
- [ ] Testing

### Week 7-8: Launch
- [ ] Pilot onboarding
- [ ] Bug fixes
- [ ] Documentation

---

## Appendix

### Competitive Analysis

| Feature | LaundryOS | GetSwipe | Manual |
|---------|-----------|----------|--------|
| WhatsApp Auto | ✅ | ❌ | ❌ |
| No Customer App | ✅ | ❌ | ✅ |
| UPI Links | ✅ | ✅ | ❌ |
| Price | ₹499 | ₹999+ | Free |
| Learning Curve | Low | High | None |

### Item Price List (Default)
```
Shirt (Wash & Iron)    - ₹30
Shirt (Iron only)      - ₹15
Pant (Wash & Iron)     - ₹40
Pant (Iron only)       - ₹20
Saree                  - ₹80
Bedsheet (Single)      - ₹50
Bedsheet (Double)      - ₹80
Blanket                - ₹150
Curtain (per panel)    - ₹100
```

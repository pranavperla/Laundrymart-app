# LaundryOS - Feature Specification

## MVP Features (Day 1-45)

### 1. Authentication & Multi-tenancy

| Feature | Description | Priority |
|---------|-------------|----------|
| Phone OTP Login | Owner logs in via OTP sent to WhatsApp | P0 |
| Tenant Isolation | Each laundry's data completely separate | P0 |
| Session Management | JWT tokens, 7-day expiry | P0 |
| Single User | One owner account per tenant (MVP) | P0 |

**Acceptance Criteria:**
- Owner enters phone → receives OTP in <10 seconds
- OTP valid for 5 minutes
- Login persists for 7 days
- No password to remember

---

### 2. Order Management

| Feature | Description | Priority |
|---------|-------------|----------|
| Create Order | Phone, name, items, amount, dates | P0 |
| Order List | Today's orders, filterable | P0 |
| Status Update | Single tap status change | P0 |
| Bulk Status | Select multiple, update together | P0 |
| Order Search | By phone, order ID, customer name | P0 |
| Order Edit | Modify items, amount before delivery | P0 |
| Order Cancel | With reason, notifies customer | P0 |

**Order Statuses:**
```
RECEIVED (default)
    ↓
WASHING
    ↓
IRONING
    ↓
READY ← triggers pickup notification
    ↓
DELIVERED ← closes order
```

**Item Management:**
- Pre-defined items with default prices
- Quantity per item
- Auto-calculate total
- Manual price override

**Acceptance Criteria:**
- Order created in <30 seconds
- Status update in <5 seconds
- Bulk update 10 orders in <10 seconds
- Search returns results in <2 seconds

---

### 3. Customer Management

| Feature | Description | Priority |
|---------|-------------|----------|
| Auto-create Customer | Created on first order | P0 |
| Customer Lookup | Search by phone | P0 |
| Order History | All orders for customer | P0 |
| Customer Profile | Name, phone, stats | P0 |
| Repeat Customer Badge | Visual indicator | P1 |

**Auto-captured Data:**
```
- Phone number (primary key)
- Name (from first order)
- Total orders count
- Total amount spent
- Outstanding balance
- Last order date
- First order date
```

**Acceptance Criteria:**
- Phone number auto-formats (+91)
- Repeat customer recognized instantly
- One tap to create new order for existing customer

---

### 4. WhatsApp Integration

| Feature | Description | Priority |
|---------|-------------|----------|
| Order Confirmation | Auto-send on order create | P0 |
| Status Updates | Auto-send on status change | P0 |
| Ready Notification | Special message with payment link | P0 |
| Payment Reminder | 24h after ready, if unpaid | P0 |
| Pickup Reminder | 48h after ready | P1 |
| Message Templates | Customizable per tenant | P1 |
| Inbound Handling | Basic "STATUS" keyword reply | P1 |

**Message Flow:**
```
Order Created → Confirmation (immediate)
Status Changed → Update (immediate)
Order Ready → Pickup + Payment link (immediate)
24h after Ready, Unpaid → Payment reminder
48h after Ready → Final pickup reminder
```

**Template Variables:**
```
{customer_name}
{order_id}
{item_list}
{amount}
{ready_date}
{laundry_name}
{laundry_phone}
{laundry_address}
{payment_link}
```

**Acceptance Criteria:**
- Message sent within 30 seconds of trigger
- 95%+ delivery rate
- Clear, human-sounding messages
- Payment link works in message

---

### 5. Payment Tracking

| Feature | Description | Priority |
|---------|-------------|----------|
| UPI Link Generation | Pre-filled amount | P0 |
| Payment Status | Pending/Paid/Cash | P0 |
| Mark as Paid | Manual button (for cash) | P0 |
| Pending List | Filter unpaid orders | P0 |
| Daily Summary | Total collected today | P1 |

**UPI Link Format:**
```
upi://pay?pa={upi_id}&pn={laundry_name}&am={amount}&tn=Order%20{order_id}
```

**Payment Statuses:**
```
PENDING (default)
PAID_UPI (auto-detected or manual)
PAID_CASH (manual)
```

**Acceptance Criteria:**
- UPI link opens PhonePe/GPay correctly
- Amount pre-filled
- Order ID in transaction note
- One tap to mark cash payment

---

### 6. Owner Dashboard (Web)

| Screen | Purpose | Priority |
|--------|---------|----------|
| Today's Orders | Default landing page | P0 |
| Create Order | Quick order form | P0 |
| All Orders | Search, filter, paginate | P0 |
| Order Detail | Full order view | P0 |
| Customers | Customer list | P0 |
| Customer Detail | Profile + history | P0 |
| Payments | Pending payments view | P0 |
| Settings | Basic config | P1 |

**Design Principles:**
- Mobile-first (90% usage)
- Maximum 3 levels deep
- No horizontal scrolling
- Large touch targets (44px+)
- High contrast text
- Works on slow 4G

**Today's Orders Screen:**
```
+--------------------------------+
|  LaundryOS      [+ New Order]  |
+--------------------------------+
|  Today: 23 orders | ₹2,450     |
+--------------------------------+
| [All] [Pending] [Ready] [Done] |
+--------------------------------+
| #1234 | Ramesh | 3 items       |
| Ready | ₹150 | [Paid ✓]        |
+--------------------------------+
| #1235 | Priya | 5 items        |
| Washing | ₹280 | [Pending]     |
+--------------------------------+
| #1236 | Kumar | 2 items        |
| Received | ₹80 | [Pending]     |
+--------------------------------+
```

**Create Order Screen:**
```
+--------------------------------+
|  ← New Order                   |
+--------------------------------+
| Customer Phone                 |
| [+91] [9876543210        ]     |
+--------------------------------+
| Customer Name (auto-fill)      |
| [Ramesh Kumar            ]     |
+--------------------------------+
| Items                          |
| Shirt (W&I)  [−] 3 [+]   ₹90  |
| Pant (W&I)   [−] 2 [+]   ₹80  |
| [+ Add Item]                   |
+--------------------------------+
| Ready by: [Tomorrow ▼] [6 PM▼] |
+--------------------------------+
| Pickup/Delivery: [No ▼]        |
+--------------------------------+
| Total: ₹170                    |
+--------------------------------+
|      [ Create Order ]          |
+--------------------------------+
```

---

### 7. Settings

| Setting | Description | Priority |
|---------|-------------|----------|
| Laundry Name | Display name | P0 |
| Phone Number | Contact number | P0 |
| Address | For pickup messages | P0 |
| UPI ID | For payment links | P0 |
| Working Hours | For messages | P1 |
| Item Prices | Default price list | P1 |
| Message Templates | Customize text | P1 |

---

## Post-MVP Features (Day 46-90)

### 8. Multi-user Access

| Feature | Description | Priority |
|---------|-------------|----------|
| Add Staff User | Owner adds helper | P1 |
| Role Permissions | Staff can't see payments | P1 |
| Activity Log | Who did what | P1 |

**Roles:**
```
OWNER: Full access
STAFF: Create orders, update status, view customers
       No access: payments, settings, delete
```

---

### 9. Reports & Analytics

| Feature | Description | Priority |
|---------|-------------|----------|
| Daily Summary | Orders, revenue, pending | P1 |
| Weekly Report | WhatsApp to owner | P1 |
| Customer Insights | Top customers, frequency | P2 |
| Busy Hours | Peak time analysis | P2 |

---

### 10. Advanced WhatsApp

| Feature | Description | Priority |
|---------|-------------|----------|
| Custom Keywords | Owner defines auto-replies | P1 |
| Order Status Query | Customer texts "STATUS 1234" | P1 |
| New Order via WhatsApp | Customer requests pickup | P2 |
| Voice Note Support | Forward to owner | P2 |

---

## Future Roadmap (Day 90+)

### 11. AI Call Assistant (Phase 2)

| Feature | Description | Priority |
|---------|-------------|----------|
| Answer Calls | Basic IVR in regional language | P2 |
| Status Inquiry | "Your order is ready" | P2 |
| Pickup Request | Capture details, notify owner | P2 |
| Escalation | "Connecting to owner..." | P2 |

**Call Flow:**
```
Customer calls →
AI: "Welcome to Sri Lakshmi Laundry.
     Press 1 for order status.
     Press 2 to schedule pickup.
     Press 0 to talk to owner."

1 → "Please enter your phone number"
   → Looks up latest order
   → "Your order 1234 is ready. Amount ₹150."

2 → "When should we pick up?"
   → Captures date/time
   → Creates order, notifies owner

0 → Transfers to owner's phone
```

---

### 12. Multi-branch Support

| Feature | Description | Priority |
|---------|-------------|----------|
| Add Branch | Same owner, different location | P2 |
| Branch Switching | Quick switch in dashboard | P2 |
| Branch Reports | Per-branch analytics | P2 |

---

### 13. Delivery Management

| Feature | Description | Priority |
|---------|-------------|----------|
| Delivery Partner | Assign to order | P2 |
| Route Optimization | Group nearby deliveries | P3 |
| Customer Tracking | "Driver on the way" | P3 |

---

## Feature Dependencies

```
Authentication
     ↓
Multi-tenancy
     ↓
Customer Management ←→ Order Management
     ↓                      ↓
     └──────→ WhatsApp Integration
                    ↓
            Payment Tracking
                    ↓
              Dashboard
                    ↓
              Settings
```

---

## Non-Functional Requirements

### Performance
- Page load: < 2 seconds on 4G
- API response: < 500ms
- WhatsApp send: < 30 seconds
- Support 100 concurrent users per tenant

### Reliability
- 99.5% uptime
- WhatsApp fallback to SMS (future)
- Offline order creation (PWA, future)

### Security
- Data encrypted at rest
- HTTPS everywhere
- Phone OTP only (no passwords)
- Tenant data isolation

### Scalability
- Support 1000 tenants
- 100,000 orders/day total
- 500,000 WhatsApp messages/day

---

## Technical Constraints

1. **WhatsApp Business API** requires approved templates
2. **UPI deep links** have no payment confirmation callback
3. **OTP costs** ~₹0.15 per SMS (use WhatsApp OTP when possible)
4. **WhatsApp template approval** takes 24-48 hours

---

## Out of Scope (MVP)

- Customer mobile app
- Loyalty programs
- Reviews/ratings
- Inventory management
- Accounting integration
- Multi-language support
- Marketing automation
- Social media integration

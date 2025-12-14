# LaundryOS

> WhatsApp-first Laundry Management System for small Indian businesses

LaundryOS helps laundry owners automate customer communication, manage orders, and track payments - all through WhatsApp. Customers never need to download an app.

## Features

- **Order Management**: Create orders in < 30 seconds, track status from Received → Ready → Delivered
- **WhatsApp Automation**: Auto-send order confirmations, status updates, and payment reminders
- **Payment Tracking**: Generate UPI payment links, track pending payments
- **Customer Database**: Auto-build customer profiles, track order history
- **Mobile-First Dashboard**: Works perfectly on owner's smartphone

## Tech Stack

- **Backend**: Python (FastAPI), PostgreSQL, Redis
- **Frontend**: Next.js 14, React, TailwindCSS
- **Messaging**: WhatsApp Business API (Gupshup/Twilio)
- **Deployment**: Docker, Docker Compose

## Quick Start

### Prerequisites

- Docker and Docker Compose
- WhatsApp Business API account (Gupshup or Twilio)

### Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-org/laundryos.git
   cd laundryos
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

3. **Start services**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Dashboard: http://localhost:3000
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Local Development (without Docker)

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Dashboard:**
```bash
cd dashboard
npm install
npm run dev
```

## Project Structure

```
laundryos/
├── docs/                   # Documentation
│   ├── PRD.md             # Product Requirements
│   ├── FEATURES.md        # Feature Specifications
│   ├── DATA_MODELS.md     # Database Schema
│   └── API_DESIGN.md      # API Documentation
│
├── backend/               # FastAPI Backend
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── core/         # Config, security, database
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   └── services/     # Business logic
│   ├── tests/
│   └── requirements.txt
│
├── dashboard/            # Next.js Frontend
│   ├── src/
│   │   ├── app/         # App routes
│   │   ├── components/  # React components
│   │   └── lib/         # Utilities, API client
│   └── package.json
│
├── docker-compose.yml
└── README.md
```

## API Overview

### Authentication
```
POST /api/v1/auth/otp/send    - Send OTP
POST /api/v1/auth/otp/verify  - Verify OTP & get token
```

### Orders
```
GET    /api/v1/orders         - List orders
POST   /api/v1/orders         - Create order
PATCH  /api/v1/orders/{id}/status - Update status
POST   /api/v1/orders/bulk/status - Bulk update
```

### Customers
```
GET    /api/v1/customers      - List customers
GET    /api/v1/customers/phone/{phone} - Find by phone
```

### Payments
```
POST   /api/v1/payments/upi-link     - Generate UPI link
POST   /api/v1/payments/{id}/mark-paid - Mark as paid
GET    /api/v1/payments/pending      - List pending
```

See [API_DESIGN.md](docs/API_DESIGN.md) for complete API documentation.

## WhatsApp Setup

### Gupshup (Recommended)

1. Create account at [gupshup.io](https://www.gupshup.io)
2. Set up WhatsApp Business API
3. Get API key and app name
4. Register message templates
5. Configure webhook URL: `https://your-domain/api/v1/webhooks/whatsapp`

### Message Templates

Templates need approval from WhatsApp. See default templates in `backend/app/services/whatsapp.py`:

- `order_confirmation` - Sent when order is created
- `status_update` - Sent when status changes
- `ready_notification` - Sent when order is ready (includes payment link)
- `payment_reminder` - Sent 24h after ready, if unpaid

## Deployment

### Production with Docker

```bash
# Create production environment
cp .env.example .env.production
# Edit with production values

# Deploy with production profile
docker-compose --profile production up -d
```

### Cloud Deployment

Recommended platforms:
- **AWS**: ECS, RDS (PostgreSQL), ElastiCache (Redis)
- **GCP**: Cloud Run, Cloud SQL, Memorystore
- **DigitalOcean**: App Platform, Managed PostgreSQL, Managed Redis

## Pricing Plans

| Plan | Price | Features |
|------|-------|----------|
| Basic | ₹499/month | 500 WhatsApp/month, 1 user |
| Pro | ₹999/month | 2000 WhatsApp/month, 3 users |
| Business | ₹2,499/month | Unlimited, AI calling |

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is proprietary software. Contact for licensing.

## Support

- Documentation: See `/docs` folder
- Issues: GitHub Issues
- Email: support@laundryos.in

---

Built with ❤️ for Indian laundry businesses

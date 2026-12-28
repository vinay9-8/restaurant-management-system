# Spice Garden full-stack application

This is the single application repository. The React customer/admin frontend is in `frontend/`; the Flask API is in `backend/`. The original static demo and its assets are preserved under `reference-static/` for design/reference purposes.

## Local setup

1. Create MySQL database objects:
   - `mysql -u <user> -p < database/schema.sql`
2. Copy `backend/.env.example` to `backend/.env` and supply values locally. Never commit `.env`.
3. Backend:
   - `cd backend`
   - `python -m venv .venv`
   - activate the environment
   - `pip install -r requirements.txt`
   - `python run.py`
4. Frontend:
   - `cd frontend`
   - `npm install`
   - `npm run dev`
5. Open `http://localhost:5173`. The **Admin** button routes to `/admin/login`.

Create the initial admin in MySQL/application environment values `ADMIN_EMAIL` and `ADMIN_PASSWORD`. For a bcrypt password, store a bcrypt hash in `ADMIN_PASSWORD`; otherwise the API currently accepts a development plain-text match. JWT is issued after successful login.

## Required environment variables

- `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`
- `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`
- `VITE_API_BASE_URL` (frontend, optional; `/api` is used when unset)

Credentials supplied later should be placed only in local environment files or hosting-secret configuration. The repository contains names/placeholders only.

## API and schema

- Customer: `/api/menu`, `/api/reservations`, `/api/orders`, `/api/payments/verify`, `/api/otp/request`, `/api/otp/verify`
- Protected admin: `/api/admin/login`, `/api/admin/dashboard`, and resource/status routes for menu, reservations, orders, messages, reviews, gallery, settings, and blocked slots.
- `database/schema.sql` documents MySQL tables and relationships. Execute it before running the API.

Razorpay checkout is initiated from the React cart. The backend creates an order and verifies the HMAC signature. OTP codes are generated server-side, hashed, expiry-controlled, and one-time; SMTP credentials are required to send them.

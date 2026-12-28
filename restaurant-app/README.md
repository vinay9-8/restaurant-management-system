# Spice Garden full-stack application

The React customer/admin frontend connects to Flask under the same origin `/api`. MySQL stores the menu, demo reservations, demo orders, customer messages, reviews and OTPs. The existing home-page design is preserved and connected to API menu, cart, reservation and contact endpoints. The original disconnected static reference is available at `/reference-static/index.html` and remains a visual demo only.

**Portfolio demo only:** no actual food service or monetary charges. Use fictional customer data. Test payment keys are enforced in the API. Email is sent only to explicitly approved test recipients.

## Local setup (recommended when MySQL runs on your Windows PC)

Keep MySQL installed locally and listening only on loopback. Use `MYSQL_HOST=127.0.0.1`, not a Windows computer name, and do not port-forward or allow inbound public port 3306. On Windows activate a virtual environment with `.venv\Scripts\Activate.ps1` in PowerShell. The frontend and Flask API should run on the same PC; a cloud Vercel function cannot reach your local database.

Windows: run `cd restaurant-app; .\start-local.ps1` in PowerShell. It installs dependencies, prompts securely on first run, and starts Flask and Vite on loopback. It never modifies the database automatically. It reads the existing table/column metadata before starting; no schema or data is changed.

1. Create/select an empty MySQL database and user. Add backend environment variables privately (copy `backend/.env.example` to `backend/.env`; never commit). Install Python requirements in a clean virtual environment.
2. For an existing database, run `cd backend && python check_schema.py`. This checks required tables and columns without changing anything. If there are mismatches, review before making any changes. Never run the optional migration script against an existing database without explicit approval and a backup. New installations only may run `python migrate.py --apply` after choosing an empty database.
3. Optionally load `database/seed.sql` into the selected database for fictional menu/gallery settings (skip if using live data). Example: `mysql --host=<host> --user=<migration-user> --password --ssl-mode=VERIFY_IDENTITY <database> < database/seed.sql`.
4. `cd backend && python run.py` (local Flask, port 5000).
5. In another terminal `cd frontend && npm ci && npm run dev`. Open `http://localhost:5173`. Admin login is at `/admin/login`.

## Private configuration

Provision these as **server-only** environment variables, not `VITE_*` variables or Git files.

- `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`: externally reachable managed MySQL with least-privilege application account. Remote hosts must present a trusted TLS certificate matching the hostname. If the provider requires a custom public CA, supply it as an installed file and set `MYSQL_SSL_CA` to its path. Do not expose a local PC database or turn off TLS verification. Use a migration user with schema privileges separately from runtime DML permissions.
- `JWT_SECRET`: generate with `python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Store securely, minimum 32 characters.
- `ADMIN_EMAIL`: private admin email. `ADMIN_PASSWORD_HASH`: bcrypt hash of a strong unique password. Generate interactively with `python -c 'import bcrypt,getpass; print(bcrypt.hashpw(getpass.getpass().encode(), bcrypt.gensalt()).decode())'`. Never store plaintext. Existing `ADMIN_PASSWORD` is intentionally ignored.
- `RAZORPAY_KEY_ID`: starts with `rzp_test_`; `RAZORPAY_KEY_SECRET`: corresponding TEST-mode secret. Live keys are rejected. Orders use server prices, transactions and captured payment checks. Use only provider-approved sample payment details.
- `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587` (STARTTLS) or `465` (TLS), `SMTP_USER`, `SMTP_PASSWORD` (Gmail app password where supported), `SMTP_FROM` (the sending address), `SMTP_TEST_RECIPIENTS` (comma-separated approved owned test addresses; empty disables all sends). Never pass a private app password to the browser. A wrong OTP consumes that code (request a new one after the one-minute cooldown). OTP is a stand-alone test verification flow, not an authentication session.

## Vercel deployment

Do not deploy full-stack mode while the only database is local. It will fail closed without database credentials; the existing static link is independent. If a separately authorized hosted TLS MySQL database is available in the future, import the repository in a Vercel account authorized for this project, with Root Directory set to repository root (not frontend). Existing vercel.json builds the frontend and deploys the Python Flask entry `api/index.py`. Choose Preview first, add environment values privately, initialize the database separately as above, then redeploy Preview. `GET /api/health` proves connectivity; `GET /api/menu` returns available dishes. `/cart`, `/reservation`, and `/admin/login` are SPA routes and should work on direct reload. Do not promote until the preview is tested. Do not replace an existing static project's domain unless explicitly approved.

If using protected preview, authenticate with the account's approved access; no bypass keys in the frontend. Before enabling email, ensure outbound SMTP TLS on the chosen host and use a single explicitly authorized recipient. For public demonstration deployment enable request rate limiting at the hosting firewall for API writes and admin login, and set resource quotas/alerts. Existing managed MySQL is required; the application does not create or purchase database infrastructure automatically.

## Automated checks

Run `PYTHONPATH=restaurant-app/backend python -m pytest restaurant-app/backend/tests` from repository root (install pytest in dev environment), then `npm --prefix restaurant-app/frontend ci && npm --prefix restaurant-app/frontend run build`. The API tests mock MySQL cursor/provider integrations and do not access real accounts or send real email. A separate end-to-end run against a dedicated, TLS-protected test database and explicitly approved test services is required to claim real hosted integration.

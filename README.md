# A.J.P. Senior Secondary School — Website & Admissions Backend

Official web application for **A.J.P. Senior Secondary School, Sohna, Gurugram**, built with static frontend delivery and serverless **Vercel Functions** backed by **Neon Postgres**.

## Architecture

- **Frontend (`public/index.html`)**: Responsive, theme-aware school website with virtual tour, programs, sports academy, gallery, and online admission inquiry form.
- **Backend API (`api/`)**:
  - `POST /api/admissions` — Validates admission inquiries with Zod, blocks spam via honeypot + Postgres-backed sliding-window rate limiting, prevents duplicate submissions, and stores inquiries in Neon Postgres with a unique reference code (`AJP-2026-XXXXXX`).
  - `GET /api/admissions` — Admin-only endpoint (protected via constant-time `Authorization: Bearer <ADMIN_API_KEY>`) to list inquiries as JSON or export as CSV (`?format=csv`).
  - `GET /api/health` — Lightweight health and database connectivity check.
- **Security**:
  - Zero hardcoded secrets. All sensitive credentials live strictly in Vercel Secret Environment Variables (and gitignored `.env.local` locally).
  - Strict security headers (`HSTS`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/*`).
  - Client IPs are HMAC-SHA256 hashed with a server-only salt (`IP_HASH_SALT`) before storage.
  - CSV export protects against spreadsheet formula injection.

## Local Development

```bash
npm install
vercel link
vercel env pull .env.local --yes
npm run dev
```

## Testing & Verification

```bash
npm run check
```

## Deploying to Vercel

1. Connect this repository to Vercel or run `vercel link`.
2. Provision Neon Postgres via Vercel Marketplace:
   ```bash
   vercel install neon
   ```
3. Add hidden secrets on Vercel (stored as `Secret` type, never committed to Git):
   ```bash
   vercel env add ADMIN_API_KEY production
   vercel env add IP_HASH_SALT production
   ```
4. Deploy:
   ```bash
   vercel --prod
   ```

## Retrieving Inquiries (Admin)

```bash
# JSON list
curl -H "Authorization: Bearer $ADMIN_API_KEY" \
  "https://<your-domain>/api/admissions?limit=50"

# Export CSV
curl -H "Authorization: Bearer $ADMIN_API_KEY" \
  "https://<your-domain>/api/admissions?format=csv" -o ajp-admissions.csv
```

# Website 1: Golden Hour 2.0 – Emergency Response Platform

Independent React + Vite website for **Ambulance Personnel**, **Paramedics**, **Emergency Dispatchers**, and **Patient Families**.

> Hospital operational staff manage their own referrals and capacity separately on **Website 2: Golden Hour Hospital Portal** (`http://localhost:5174`).

## Local Setup & Run
1. Start the **Shared Backend** on `http://localhost:8000` (see `../shared-backend/README.md`).
2. Configure environment & install dependencies:
   ```bash
   cp .env.example .env
   npm install
   npm run dev
   ```
3. Open **http://localhost:5173**.

## Production Build & Cloud Connection
1. Update `.env` (or hosting provider environment variables) with your deployed AWS API Gateway URL:
   ```env
   VITE_API_BASE_URL=https://YOUR_API_ID.execute-api.YOUR_REGION.amazonaws.com/dev
   ```
2. Build static production assets:
   ```bash
   npm run build
   ```
3. Host `dist/` on AWS Amplify, S3 + CloudFront, Vercel, or Netlify.

## Troubleshooting
- **Offline / Network Error:** Verify `http://localhost:8000/api/health` responds `200 OK` and check `VITE_API_BASE_URL` has no trailing slash.
- **CORS Error:** Ensure backend `ALLOWED_ORIGINS` includes `http://localhost:5173` (or your cloud domain).

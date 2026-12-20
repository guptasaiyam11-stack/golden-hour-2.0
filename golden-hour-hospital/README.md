# Website 2: Golden Hour 2.0 – Hospital Portal

Independent React + Vite application exclusively for **authorized Hospital Staff**. Connects to the same **Shared Backend API** as Website 1 (`golden-hour-main`) while enforcing strict hospital-level isolation server-side (Hospital A can never view or modify Hospital B's referrals, capacity, or handovers).

## Local Setup & Run
1. Start the **Shared Backend** on `http://localhost:8000` (see `../shared-backend/README.md`).
2. Configure environment & install dependencies:
   ```bash
   cp .env.example .env
   npm install
   npm run dev
   ```
3. Open **http://localhost:5174** and select a simulated hospital (e.g., `HOSP-A`, `HOSP-B`, or `HOSP-C`).

## Production Build & Cloud Connection
1. Set `VITE_API_BASE_URL` in `.env` (or your hosting provider) to the **exact same AWS API Gateway URL** used by Website 1.
2. Build static files:
   ```bash
   npm run build
   ```
3. Host `dist/` independently on AWS Amplify, S3 + CloudFront, Vercel, or Netlify (e.g., `hospital.example.com`).

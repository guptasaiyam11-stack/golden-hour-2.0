# Deployment Guide (Shared Backend + Independent Frontends)

## Automated Script
- Windows PowerShell: `.\scripts\deploy-aws.ps1 -StackName golden-hour-2-shared-backend -Region ap-south-1`
- Linux / macOS: `./scripts/deploy-aws.sh golden-hour-2-shared-backend ap-south-1`

The script deploys ONE shared AWS SAM stack (`aws-infrastructure/template.yaml`), seeds DynamoDB, writes the identical `VITE_API_BASE_URL` into both `golden-hour-main/.env.production` and `golden-hour-hospital/.env.production`, and runs `npm run build` in both websites.

Host `golden-hour-main/dist` and `golden-hour-hospital/dist` independently (two AWS Amplify apps, two S3 + CloudFront distributions, or two Vercel/Netlify projects), with SPA fallback rewrites to `/index.html`.

# Beginner-Friendly AWS Setup Guide (Shared Backend + Two Independent Websites)

This guide assumes you have **never deployed an app to AWS before**.

> **Cost Warning:** AWS provides Free Tier/Free Plan usage allowances for services like Lambda, API Gateway, DynamoDB, SNS, and Cognito, **but services are NOT guaranteed free** and can incur charges if limits are exceeded or resources are left running. Review Section H to clean up safely.

## Section A: Create & Secure Your AWS Account
1. Open **https://aws.amazon.com/** and click **Create an AWS Account**.
2. Verify your email, create a strong root password, choose **Personal**, complete payment/card verification and SMS verification, and pick **Basic Support – Free**.
3. Open the **AWS Management Console** (https://console.aws.amazon.com/) and select your region (e.g., `ap-south-1`).
4. **Enable MFA on Root:** Go to **IAM -> Dashboard -> Add MFA for root user** and link an authenticator app. Never create or share root access keys.
5. **Create a Least-Privilege Deployer IAM User:** IAM -> Users -> Create user `golden-hour-deployer` -> Attach custom JSON policy from `aws-infrastructure/iam/deployer-policy.json` -> Security credentials -> Create CLI access key.

## Section B: Install Required Tools
Install **AWS CLI v2**, **Python 3.12**, **Node.js LTS**, **Git**, **AWS SAM CLI**, and optionally **Docker Desktop**.
Verify:
```bash
aws --version
sam --version
python --version
node --version
npm --version
git --version
```

## Section C: Configure AWS CLI
```bash
aws configure
```
Enter your IAM Access Key ID, Secret Access Key, default region (`ap-south-1`), and output format (`json`). Never paste keys into GitHub, chat, or `.env.example`.
Verify:
```bash
aws sts get-caller-identity
```

## Section D: Deploy the ONE Shared AWS Backend
```bash
cd aws-infrastructure
sam validate --lint
sam build
sam deploy --guided
```
Interactive prompts:
- `Stack Name`: `golden-hour-2-shared-backend`
- `AWS Region`: `ap-south-1`
- `EnvironmentName`: `dev`
- `DemoMode`: `true` *(set `false` for strict Cognito-only production)*
- `ReferralTimeoutSeconds`: `45`
- `MainWebsiteOrigin`: `*` *(or `https://goldenhour.example.com`)*
- `HospitalPortalOrigin`: `*` *(or `https://hospital.example.com`)*
- `Allow SAM CLI IAM role creation`: `Y` | `Confirm changes`: `Y`

Copy `ApiEndpointUrl`, `HospitalsTableName`, `CognitoUserPoolId`, and `CognitoAppClientId` from Outputs, then seed DynamoDB:
```bash
cd ..
python scripts/seed-data.py --mode cloud --table GoldenHourHospitals-dev --region ap-south-1
```

## Section E: Connect BOTH Frontends to the SAME Shared AWS Backend
In **`golden-hour-main/.env`** AND **`golden-hour-hospital/.env`**, set the **exact same** API Gateway URL:
```env
VITE_API_BASE_URL=https://YOUR_API_ID.execute-api.YOUR_REGION.amazonaws.com/dev
VITE_DEMO_MODE=true
VITE_COGNITO_REGION=ap-south-1
VITE_COGNITO_USER_POOL_ID=ap-south-1_XXXXXXXXX
VITE_COGNITO_APP_CLIENT_ID=xxxxxxxxxxxxxxxxxxxxxxxxxx
```
*(Do not put trailing slashes on `VITE_API_BASE_URL`, and never put AWS access keys in frontend `.env` files.)*

## Section F: Deploy Both Websites Independently
Build and host each frontend in its own independent hosting app / S3+CloudFront distribution:
1. **Website 1 (`golden-hour-main`):** `cd golden-hour-main && npm install && npm run build` -> deploy `dist/` to **AWS Amplify App #1** (or S3 Bucket #1 + CloudFront #1, mapped to e.g. `goldenhour.example.com` with ACM HTTPS certificate).
2. **Website 2 (`golden-hour-hospital`):** `cd golden-hour-hospital && npm install && npm run build` -> deploy `dist/` to **AWS Amplify App #2** (or S3 Bucket #2 + CloudFront #2, mapped to e.g. `hospital.example.com` with ACM HTTPS certificate).
3. Update `MainWebsiteOrigin` and `HospitalPortalOrigin` in SAM parameters to lock down CORS to those two exact HTTPS domains.

## Section G: Test Both Cloud Websites Together
1. Open Website 1 (Main) -> confirm top banner says **CLOUD MODE**.
2. Register emergency & send parallel referrals to HOSP-A, HOSP-B, HOSP-C.
3. Open Website 2 (Hospital Portal) -> sign in as HOSP-A (reject), HOSP-B (accept), leave HOSP-C unresponsive for EventBridge timeout -> fallback.
4. Confirm Website 1 shows updated statuses, select HOSP-B, submit handover, confirm receipt & mark patient received on Website 2, and verify hospital isolation (`403` across hospitals).

## Section H: Billing Monitoring & Safe Cleanup
1. Set up a monthly budget alert in **AWS Billing -> Budgets**.
2. To delete test resources cleanly:
   ```bash
   aws s3 rm s3://YOUR_HANDOVER_BUCKET_NAME --recursive
   cd aws-infrastructure
   sam delete --stack-name golden-hour-2-shared-backend --region ap-south-1
   ```
3. Delete both Amplify apps / S3 frontend buckets / CloudFront distributions and verify CloudWatch Log Groups and AWS Billing dashboard for zero residual charges.

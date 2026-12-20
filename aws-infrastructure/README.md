# AWS Shared Serverless Infrastructure

This folder contains the **single AWS SAM template (`template.yaml`)** that deploys ONE shared cloud backend for **both** Website 1 (Golden Hour Main) and Website 2 (Golden Hour Hospital Portal).

## Resources Provisioned
- **Amazon API Gateway (HTTP API v2)** configured with CORS for both website origins + Cognito JWT Authorizer
- **2 Python 3.12 AWS Lambda Functions** (`ApiRouterFunction` and `ReferralTimeoutFunction`) built directly from `../shared-backend`
- **6 Encrypted On-Demand DynamoDB Tables** with GSIs & TTL
- **Amazon SNS Topic** for emergency/referral alerts
- **Amazon EventBridge Scheduler Group + Invoke Role** for referral timeout escalation
- **Amazon Cognito User Pool, Client & RBAC Groups** (`ADMIN`, `DISPATCHER`, `PARAMEDIC`, `HOSPITAL`)
- **Private Encrypted S3 Bucket** for patient handover archives
- **Amazon CloudWatch Log Groups** (14-day retention) and least-privilege IAM policies

## Deploy
```bash
cd aws-infrastructure
sam validate --lint
sam build
sam deploy --guided
```

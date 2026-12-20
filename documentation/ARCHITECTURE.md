# Golden Hour 2.0 — Zero-Cost Local AWS Architecture

## Multi-Website + Shared Backend Topology
```
  WEBSITE 1: Golden Hour Main Website (http://localhost:5173)
  [ Patient | Paramedic | Dispatcher | Family Tracking ]
                            |
                      HTTP REST JSON
                            v
     SHARED FASTAPI BACKEND (http://localhost:8000 + /docs)
     [ Cedar Policy Engine | 7 Modular AWS Lambda Handlers ]
                            ^
                      HTTP REST JSON
                            |
  WEBSITE 2: Golden Hour Hospital Portal (http://localhost:5174)
  [ Role-Isolated Hospital Desks: HOSP-A through HOSP-J ]
                            |
                            v
    LOCAL AWS EMULATION LAYER ($0 Cloud Cost, Auto-Fallback)
    DynamoDB Local (:8001) | LocalStack (:4566) | SQLite Fallback
```

## Honest Mapping: AWS Services vs. Local Open-Source Implementations

| AWS Technology | Local Implementation in This Project | Cloud Equivalent (Not Deployed — $0 Cost) |
|---|---|---|
| **AWS Lambda** | 7 modular Python 3.12 handlers (`shared-backend/app/lambdas/`) executed via `scripts/invoke-lambdas-local.py` or `sam local invoke` | Deployed AWS Lambda functions in `aws-infrastructure/template.yaml` |
| **Amazon API Gateway** | FastAPI + Uvicorn (`http://localhost:8000`, Swagger `/docs`) routing the exact same `app/core_router.py` contract | Amazon API Gateway HTTP API v2 |
| **Amazon DynamoDB** | **DynamoDB Local (`:8001`)** or **LocalStack (`:4566`)** via Boto3 (9 GSI-indexed tables) with automatic **SQLite fallback** | 9 SSE-encrypted On-Demand DynamoDB tables |
| **Amazon SNS** | LocalStack SNS emulator (`golden-hour-alerts-local`) when running + persistent local notification feed | Amazon SNS Topic (`AlertsTopic`) |
| **Amazon EventBridge** | LocalStack EventBridge `PutEvents` rule + concurrency-safe Python timer escalation (`30–60s` timeout) | Amazon EventBridge Scheduler -> `ReferralTimeoutFunction` |
| **Amazon Cognito** | Signed HMAC-SHA256 Demo Role tokens (`LOCAL DEMO MODE`, clearly labeled) | Amazon Cognito User Pool + JWT Authorizer |
| **AWS Cedar (Open Source)** | Real `.cedar` policies (`app/auth/policies/golden_hour.cedar`) enforcing RBAC + strict hospital `forbid` isolation | Amazon Verified Permissions |
| **Amazon CloudWatch** | Structured JSON logs emitted to stdout + `shared-backend/logs/cloudwatch_local.jsonl` | CloudWatch Log Groups (`/aws/lambda/golden-hour-*`) |

> **Honesty Statement:** All local tools above run strictly on your laptop for zero-cost development and hackathon demonstration. None of them deploy to or bill AWS Cloud.

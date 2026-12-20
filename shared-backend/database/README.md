# Shared Database Directory

- **Local SQLite (Default, zero setup):** `golden_hour_shared.db` is created automatically here when `shared-backend` starts in `APP_MODE=local`. Both Website 1 (`:5173`) and Website 2 (`:5174`) read and write this single shared SQLite database.
- **DynamoDB Local (Optional Local AWS Emulation on `:8001`):** Run `python shared-backend/database/init_dynamodb_local.py` while DynamoDB Local is running to create & seed all 9 GSI-indexed tables at $0 cloud cost.
- **AWS Cloud Mode (`APP_MODE=cloud`):** Automatically uses the 9 Amazon DynamoDB tables defined in `aws-infrastructure/template.yaml`.

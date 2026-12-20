# Troubleshooting Guide (Windows 11 PowerShell)

1. **`running scripts is disabled on this system`:**
   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
   ```
2. **Ports 8000 / 5173 / 5174 already in use:**
   ```powershell
   .\scripts\stop-all.ps1
   ```
3. **LocalStack asks for `LOCALSTACK_AUTH_TOKEN`:**
   LocalStack 2026 requires a free Hobby token (`https://app.localstack.cloud/`). If you don't want to sign up for any account, use zero-account DynamoDB Local instead:
   ```powershell
   .\scripts\start-local-aws.ps1 -Mode dynamodb
   ```
4. **No Docker / Finch installed and `sam local invoke` fails:**
   Use our non-Docker direct Python Lambda runner:
   ```powershell
   python scripts\invoke-lambdas-local.py --all
   ```
   *(And `sam validate --lint` works without Docker!)*
5. **`aws` command not recognized in PowerShell:**
   Use the full Windows path:
   ```powershell
   & "C:\Program Files\Amazon\AWSCLIV2\aws.exe" dynamodb list-tables --endpoint-url http://localhost:8001
   ```
6. **Testing completely offline (no Wi-Fi):**
   Run `.\scripts\start-all.ps1 -OfflineWeather` so weather immediately uses simulated winter fog sample data with zero outbound requests.

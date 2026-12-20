"""AWS Lambda entrypoint reference wrapper.

`aws-infrastructure/template.yaml` bundles `../shared-backend` directly so both
local FastAPI and AWS Lambda run the exact same `app.core_router` code without
duplication. These functions mirror the SAM handlers (`app.lambda_entry`).
"""

import os
import sys

SHARED_BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "shared-backend"))
if SHARED_BACKEND not in sys.path:
    sys.path.insert(0, SHARED_BACKEND)

from app.lambda_entry import lambda_handler, timeout_handler  # noqa: E402, F401

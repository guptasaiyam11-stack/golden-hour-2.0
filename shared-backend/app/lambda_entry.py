"""AWS Lambda Entrypoints for Amazon API Gateway HTTP API & EventBridge Scheduler."""

from typing import Any, Dict

from app.core_router import dispatch_request, process_timeout_event


def lambda_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    return dispatch_request(event)


def timeout_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    return process_timeout_event(event)

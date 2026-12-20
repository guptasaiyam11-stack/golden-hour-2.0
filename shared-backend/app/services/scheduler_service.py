"""Referral timeout scheduler using AWS EventBridge Scheduler (AWS mode)
or thread-safe local timers (LOCAL_DEMO mode).
"""

import json
import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, Optional

from app.config import Settings

logger = logging.getLogger("golden_hour.scheduler")

_LOCAL_TIMERS: Dict[str, threading.Timer] = {}
_LOCAL_LOCK = threading.Lock()


class TimeoutSchedulerService:
    def __init__(self, settings: Settings, local_callback: Optional[Callable[[str, str], None]] = None):
        self.settings = settings
        self.local_callback = local_callback
        self._client = None

    def _get_scheduler_client(self):
        if self._client is None:
            import boto3

            self._client = boto3.client("scheduler", region_name=self.settings.aws_region)
        return self._client

    def _schedule_name(self, referral_id: str) -> str:
        safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in referral_id)
        return f"gh2-timeout-{safe}"[:64]

    def schedule_referral_timeout(
        self,
        referral_id: str,
        emergency_id: str,
        timeout_seconds: int,
    ) -> Dict[str, Any]:
        run_at = datetime.now(timezone.utc) + timedelta(seconds=timeout_seconds)
        schedule_name = self._schedule_name(referral_id)

        if self.settings.app_mode == 'cloud' and self.settings.timeout_lambda_arn and self.settings.scheduler_role_arn:
            at_expr = run_at.strftime("at(%Y-%m-%dT%H:%M:%S)")
            payload = {
                "source": "golden-hour.eventbridge-scheduler",
                "action": "PROCESS_REFERRAL_TIMEOUT",
                "referral_id": referral_id,
                "emergency_id": emergency_id,
            }
            try:
                self._get_scheduler_client().create_schedule(
                    Name=schedule_name,
                    GroupName=self.settings.scheduler_group_name,
                    ScheduleExpression=at_expr,
                    ScheduleExpressionTimezone="UTC",
                    FlexibleTimeWindow={"Mode": "OFF"},
                    ActionAfterCompletion="DELETE",
                    Target={
                        "Arn": self.settings.timeout_lambda_arn,
                        "RoleArn": self.settings.scheduler_role_arn,
                        "Input": json.dumps(payload),
                    },
                )
                return {
                    "mode": "AWS_EVENTBRIDGE_SCHEDULER",
                    "schedule_name": schedule_name,
                    "scheduled_for": run_at.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                }
            except Exception as exc:
                logger.error("EventBridge Scheduler create_schedule failed: %s", exc)
                return {
                    "mode": "AWS_EVENTBRIDGE_SCHEDULER_ERROR",
                    "schedule_name": schedule_name,
                    "error": str(exc),
                }

        with _LOCAL_LOCK:
            existing = _LOCAL_TIMERS.pop(referral_id, None)
            if existing:
                existing.cancel()

            def _fire():
                with _LOCAL_LOCK:
                    _LOCAL_TIMERS.pop(referral_id, None)
                if self.local_callback:
                    try:
                        self.local_callback(referral_id, emergency_id)
                    except Exception as exc:
                        logger.error("Local timeout callback failed for %s: %s", referral_id, exc)

            timer = threading.Timer(float(timeout_seconds), _fire)
            timer.daemon = True
            _LOCAL_TIMERS[referral_id] = timer
            timer.start()

        eb_event_id = None
        if self.settings.localstack_endpoint_url:
            try:
                import boto3
                eb = boto3.client(
                    "events",
                    endpoint_url=self.settings.localstack_endpoint_url,
                    region_name=self.settings.aws_region,
                    aws_access_key_id=self.settings.aws_access_key_id or "test",
                    aws_secret_access_key=self.settings.aws_secret_access_key or "test",
                )
                eb_resp = eb.put_events(
                    Entries=[{
                        "Source": "golden-hour.referrals",
                        "DetailType": "ReferralTimeoutScheduled",
                        "Detail": json.dumps({"referral_id": referral_id, "emergency_id": emergency_id, "timeout_seconds": timeout_seconds}),
                    }]
                )
                entries = eb_resp.get("Entries") or []
                eb_event_id = entries[0].get("EventId") if entries else None
            except Exception:
                eb_event_id = None

        return {
            "mode": "LOCALSTACK_EVENTBRIDGE_AND_TIMER" if eb_event_id else "LOCAL_DEMO_TIMER",
            "localstack_event_id": eb_event_id,
            "schedule_name": schedule_name,
            "scheduled_for": run_at.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        }

    def cancel_referral_timeout(self, referral_id: str) -> None:
        schedule_name = self._schedule_name(referral_id)
        if self.settings.app_mode == 'cloud' and self.settings.timeout_lambda_arn:
            try:
                self._get_scheduler_client().delete_schedule(
                    Name=schedule_name,
                    GroupName=self.settings.scheduler_group_name,
                )
            except Exception:
                pass
            return

        with _LOCAL_LOCK:
            timer = _LOCAL_TIMERS.pop(referral_id, None)
            if timer:
                timer.cancel()


def cancel_all_local_timers() -> None:
    with _LOCAL_LOCK:
        for timer in _LOCAL_TIMERS.values():
            timer.cancel()
        _LOCAL_TIMERS.clear()

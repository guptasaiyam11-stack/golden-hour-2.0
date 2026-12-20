"""Notification service supporting LocalStack SNS (local emulator), AWS SNS (cloud),
and persistent local notification feed (zero-install offline mode).
"""

import json
import logging
import uuid
from typing import Any, Dict, Optional

from app.config import Settings, get_runtime_label
from app.database_base import BaseRepository
from app.utils.audit_logger import write_local_cloudwatch_log
from app.utils.http_utils import utc_now_iso

logger = logging.getLogger("golden_hour.notifications")


class NotificationService:
    def __init__(self, db: BaseRepository, settings: Settings):
        self.db = db
        self.settings = settings
        self._sns = None

    def _get_sns(self):
        if self._sns is None:
            import boto3

            kwargs: Dict[str, Any] = {"region_name": self.settings.aws_region}
            if self.settings.localstack_endpoint_url:
                kwargs["endpoint_url"] = self.settings.localstack_endpoint_url
                kwargs["aws_access_key_id"] = self.settings.aws_access_key_id or "test"
                kwargs["aws_secret_access_key"] = self.settings.aws_secret_access_key or "test"
            self._sns = boto3.client("sns", **kwargs)
        return self._sns

    def send(
        self,
        title: str,
        message: str,
        severity: str = "INFO",
        target_role: str = "DISPATCHER",
        target_hospital_id: Optional[str] = None,
        emergency_id: Optional[str] = None,
        referral_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        mode = get_runtime_label(self.settings)
        delivery_channel = "LOCAL_DEMO_FEED"
        sns_message_id = None

        use_localstack_sns = bool(self.settings.localstack_endpoint_url and self.settings.sns_topic_arn)
        use_cloud_sns = bool(self.settings.app_mode == "cloud" and not self.settings.localstack_endpoint_url and self.settings.sns_topic_arn)

        if use_localstack_sns or use_cloud_sns:
            try:
                resp = self._get_sns().publish(
                    TopicArn=self.settings.sns_topic_arn,
                    Subject=f"[Golden Hour 2.0][{severity}] {title}"[:100],
                    Message=json.dumps(
                        {
                            "title": title,
                            "message": message,
                            "severity": severity,
                            "target_role": target_role,
                            "target_hospital_id": target_hospital_id,
                            "emergency_id": emergency_id,
                            "referral_id": referral_id,
                            "timestamp": utc_now_iso(),
                        }
                    ),
                )
                sns_message_id = resp.get("MessageId")
                delivery_channel = "LOCALSTACK_SNS_EMULATOR" if use_localstack_sns else "AWS_SNS"
            except Exception as exc:
                logger.warning("SNS publish unavailable (%s); recorded in local feed.", exc)
                delivery_channel = "LOCAL_DEMO_FEED_FALLBACK"

        record = {
            "notification_id": f"NTF-{uuid.uuid4().hex[:10].upper()}",
            "title": title,
            "message": message,
            "severity": severity,
            "target_role": target_role,
            "target_hospital_id": target_hospital_id,
            "emergency_id": emergency_id,
            "referral_id": referral_id,
            "delivery_channel": delivery_channel,
            "sns_message_id": sns_message_id,
            "runtime_mode": mode,
            "created_at": utc_now_iso(),
        }
        self.db.put_notification(record)
        write_local_cloudwatch_log({"event": "NOTIFICATION", **record})
        return record

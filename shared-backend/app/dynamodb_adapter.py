"""Boto3 DynamoDB adapter supporting DynamoDB Local (http://localhost:8001) & AWS DynamoDB."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.config import Settings
from app.database_base import BaseRepository
from app.utils.http_utils import utc_now_iso


def _to_dynamo(obj: Any) -> Any:
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamo(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        return [_to_dynamo(v) for v in obj]
    return obj


def _from_dynamo(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    if isinstance(obj, dict):
        return {k: _from_dynamo(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_dynamo(v) for v in obj]
    return obj


class DynamoDBRepository(BaseRepository):
    def __init__(self, settings: Settings, boto3_resource: Any = None, key_cls: Any = None, client_error_cls: Any = None):
        self.settings = settings
        self.storage_backend = "DYNAMODB_LOCAL" if settings.dynamodb_endpoint_url else "AWS_DYNAMODB"
        if boto3_resource is not None:
            self._resource = boto3_resource
            self._Key = key_cls
            self._ClientError = client_error_cls or Exception
        else:
            import boto3
            from boto3.dynamodb.conditions import Key
            from botocore.exceptions import ClientError

            self._Key = Key
            self._ClientError = ClientError
            kwargs: Dict[str, Any] = {"region_name": settings.aws_region}
            if settings.dynamodb_endpoint_url:
                kwargs["endpoint_url"] = settings.dynamodb_endpoint_url
                kwargs["aws_access_key_id"] = settings.aws_access_key_id or "fakeMyKeyId"
                kwargs["aws_secret_access_key"] = settings.aws_secret_access_key or "fakeSecretAccessKey"
            self._resource = boto3.resource("dynamodb", **kwargs)

        self.patients = self._resource.Table(settings.patients_table)
        self.emergencies = self._resource.Table(settings.emergencies_table)
        self.hospitals = self._resource.Table(settings.hospitals_table)
        self.referrals = self._resource.Table(settings.referrals_table)
        self.ambulances = self._resource.Table(settings.ambulances_table)
        self.notifications = self._resource.Table(settings.notifications_table)
        self.handovers = self._resource.Table(settings.handovers_table)
        self.tracking = self._resource.Table(settings.tracking_table)
        self.audit = self._resource.Table(settings.audit_table)

    def _is_cond_fail(self, exc: Exception) -> bool:
        return ((getattr(exc, "response", None) or {}).get("Error") or {}).get("Code") == "ConditionalCheckFailedException"

    def put_patient(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.patients.put_item(Item=_to_dynamo({**item, "entity_partition": "PATIENT", "created_at": item.get("created_at") or utc_now_iso()}))
        return item

    def get_patient(self, patient_id: str) -> Optional[Dict[str, Any]]:
        item = self.patients.get_item(Key={"patient_id": patient_id}).get("Item")
        return _from_dynamo(item) if item else None

    def list_patients(self, limit: int = 100) -> List[Dict[str, Any]]:
        resp = self.patients.query(IndexName="partition-created-index", KeyConditionExpression=self._Key("entity_partition").eq("PATIENT"), ScanIndexForward=False, Limit=limit)
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def delete_patient(self, patient_id: str) -> bool:
        try:
            self.patients.delete_item(Key={"patient_id": patient_id}, ConditionExpression="attribute_exists(patient_id)")
            return True
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return False
            raise

    def put_emergency(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.emergencies.put_item(Item=_to_dynamo({**item, "entity_partition": "EMERGENCY"}))
        return item

    def get_emergency(self, emergency_id: str) -> Optional[Dict[str, Any]]:
        item = self.emergencies.get_item(Key={"emergency_id": emergency_id}).get("Item")
        return _from_dynamo(item) if item else None

    def list_emergencies(self, status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        if status:
            resp = self.emergencies.query(IndexName="status-created-index", KeyConditionExpression=self._Key("status").eq(status), ScanIndexForward=False, Limit=limit)
        else:
            resp = self.emergencies.query(IndexName="partition-created-index", KeyConditionExpression=self._Key("entity_partition").eq("EMERGENCY"), ScanIndexForward=False, Limit=limit)
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def update_emergency(self, emergency_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        expr_names, expr_values, parts = {}, {}, []
        for idx, (k, v) in enumerate(updates.items()):
            if v is None: continue
            nk, vk = f"#k{idx}", f":v{idx}"
            expr_names[nk], expr_values[vk] = k, _to_dynamo(v)
            parts.append(f"{nk} = {vk}")
        if not parts: return self.get_emergency(emergency_id)
        try:
            resp = self.emergencies.update_item(Key={"emergency_id": emergency_id}, UpdateExpression="SET " + ", ".join(parts), ConditionExpression="attribute_exists(emergency_id)", ExpressionAttributeNames=expr_names, ExpressionAttributeValues=expr_values, ReturnValues="ALL_NEW")
            return _from_dynamo(resp["Attributes"])
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return None
            raise

    def delete_emergency(self, emergency_id: str) -> bool:
        try:
            self.emergencies.delete_item(Key={"emergency_id": emergency_id}, ConditionExpression="attribute_exists(emergency_id)")
            return True
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return False
            raise

    def get_emergency_by_idempotency_key(self, key: str) -> Optional[Dict[str, Any]]:
        item = self.audit.get_item(Key={"pk": f"IDEM#{key}", "sk": "KEY"}).get("Item")
        return self.get_emergency(item["emergency_id"]) if item else None

    def save_idempotency_key(self, key: str, emergency_id: str) -> None:
        try:
            self.audit.put_item(Item=_to_dynamo({"pk": f"IDEM#{key}", "sk": "KEY", "record_type": "IDEMPOTENCY", "emergency_id": emergency_id, "created_at": utc_now_iso()}), ConditionExpression="attribute_not_exists(pk)")
        except self._ClientError as exc:
            if not self._is_cond_fail(exc): raise

    def put_hospital(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.hospitals.put_item(Item=_to_dynamo({**item, "entity_partition": "HOSPITAL"}))
        return item

    def get_hospital(self, hospital_id: str) -> Optional[Dict[str, Any]]:
        item = self.hospitals.get_item(Key={"hospital_id": hospital_id}).get("Item")
        return _from_dynamo(item) if item else None

    def list_hospitals(self) -> List[Dict[str, Any]]:
        resp = self.hospitals.query(IndexName="partition-hospital-index", KeyConditionExpression=self._Key("entity_partition").eq("HOSPITAL"))
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def update_hospital(self, hospital_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        expr_names, expr_values, parts = {}, {}, []
        for idx, (k, v) in enumerate(updates.items()):
            if v is None: continue
            nk, vk = f"#k{idx}", f":v{idx}"
            expr_names[nk], expr_values[vk] = k, _to_dynamo(v)
            parts.append(f"{nk} = {vk}")
        try:
            resp = self.hospitals.update_item(Key={"hospital_id": hospital_id}, UpdateExpression="SET " + ", ".join(parts), ConditionExpression="attribute_exists(hospital_id)", ExpressionAttributeNames=expr_names, ExpressionAttributeValues=expr_values, ReturnValues="ALL_NEW")
            return _from_dynamo(resp["Attributes"])
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return None
            raise

    def put_ambulance(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.ambulances.put_item(Item=_to_dynamo({**item, "entity_partition": "AMBULANCE"}))
        return item

    def get_ambulance(self, ambulance_id: str) -> Optional[Dict[str, Any]]:
        item = self.ambulances.get_item(Key={"ambulance_id": ambulance_id}).get("Item")
        return _from_dynamo(item) if item else None

    def list_ambulances(self) -> List[Dict[str, Any]]:
        resp = self.ambulances.query(IndexName="partition-ambulance-index", KeyConditionExpression=self._Key("entity_partition").eq("AMBULANCE"))
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def update_ambulance(self, ambulance_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        expr_names, expr_values, parts, remove_parts = {}, {}, [], []
        for idx, (k, v) in enumerate(updates.items()):
            nk = f"#k{idx}"
            expr_names[nk] = k
            if v is None: remove_parts.append(nk)
            else:
                vk = f":v{idx}"
                expr_values[vk] = _to_dynamo(v)
                parts.append(f"{nk} = {vk}")
        uexpr = ("SET " + ", ".join(parts) if parts else "") + ((" " if parts else "") + "REMOVE " + ", ".join(remove_parts) if remove_parts else "")
        if not uexpr: return self.get_ambulance(ambulance_id)
        try:
            kwargs: Dict[str, Any] = {"Key": {"ambulance_id": ambulance_id}, "UpdateExpression": uexpr, "ConditionExpression": "attribute_exists(ambulance_id)", "ExpressionAttributeNames": expr_names, "ReturnValues": "ALL_NEW"}
            if expr_values: kwargs["ExpressionAttributeValues"] = expr_values
            return _from_dynamo(self.ambulances.update_item(**kwargs)["Attributes"])
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return None
            raise

    def delete_ambulance(self, ambulance_id: str) -> bool:
        try:
            self.ambulances.delete_item(Key={"ambulance_id": ambulance_id}, ConditionExpression="attribute_exists(ambulance_id)")
            return True
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return False
            raise

    def put_referral_if_not_exists(self, item: Dict[str, Any]) -> bool:
        try:
            self.referrals.put_item(Item=_to_dynamo({**item, "entity_partition": "REFERRAL"}), ConditionExpression="attribute_not_exists(referral_id)")
            return True
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return False
            raise

    def get_referral(self, referral_id: str) -> Optional[Dict[str, Any]]:
        item = self.referrals.get_item(Key={"referral_id": referral_id}).get("Item")
        return _from_dynamo(item) if item else None

    def list_referrals_by_emergency(self, emergency_id: str) -> List[Dict[str, Any]]:
        resp = self.referrals.query(IndexName="emergency-created-index", KeyConditionExpression=self._Key("emergency_id").eq(emergency_id), ScanIndexForward=True)
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def list_referrals_by_hospital(self, hospital_id: str) -> List[Dict[str, Any]]:
        resp = self.referrals.query(IndexName="hospital-created-index", KeyConditionExpression=self._Key("hospital_id").eq(hospital_id), ScanIndexForward=False)
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def list_all_referrals(self) -> List[Dict[str, Any]]:
        resp = self.referrals.query(IndexName="partition-created-index", KeyConditionExpression=self._Key("entity_partition").eq("REFERRAL"), ScanIndexForward=False, Limit=500)
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def conditional_update_referral_status(self, referral_id: str, expected_statuses: List[str], updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        expr_names = {"#rs": "referral_status"}
        expr_values: Dict[str, Any] = {}
        cond_placeholders = []
        for i, st in enumerate(expected_statuses):
            key = f":exp{i}"
            expr_values[key] = st
            cond_placeholders.append(key)
        parts = []
        for idx, (k, v) in enumerate(updates.items()):
            if v is None: continue
            nk = "#rs" if k == "referral_status" else f"#k{idx}"
            if k != "referral_status": expr_names[nk] = k
            vk = f":v{idx}"
            expr_values[vk] = _to_dynamo(v)
            parts.append(f"{nk} = {vk}")
        try:
            resp = self.referrals.update_item(Key={"referral_id": referral_id}, UpdateExpression="SET " + ", ".join(parts), ConditionExpression=f"#rs IN ({', '.join(cond_placeholders)})", ExpressionAttributeNames=expr_names, ExpressionAttributeValues=expr_values, ReturnValues="ALL_NEW")
            return _from_dynamo(resp["Attributes"])
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return None
            raise

    def put_handover(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.handovers.put_item(Item=_to_dynamo(item))
        return item

    def get_handover_by_emergency(self, emergency_id: str) -> Optional[Dict[str, Any]]:
        items = self.handovers.query(IndexName="emergency-created-index", KeyConditionExpression=self._Key("emergency_id").eq(emergency_id), ScanIndexForward=False, Limit=1).get("Items", [])
        return _from_dynamo(items[0]) if items else None

    def get_handover(self, handover_id: str) -> Optional[Dict[str, Any]]:
        item = self.handovers.get_item(Key={"handover_id": handover_id}).get("Item")
        return _from_dynamo(item) if item else None

    def list_handovers_by_hospital(self, hospital_id: str) -> List[Dict[str, Any]]:
        resp = self.handovers.query(IndexName="hospital-created-index", KeyConditionExpression=self._Key("hospital_id").eq(hospital_id), ScanIndexForward=False)
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def update_handover(self, handover_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        expr_names, expr_values, parts = {}, {}, []
        for idx, (k, v) in enumerate(updates.items()):
            if v is None: continue
            nk, vk = f"#k{idx}", f":v{idx}"
            expr_names[nk], expr_values[vk] = k, _to_dynamo(v)
            parts.append(f"{nk} = {vk}")
        try:
            return _from_dynamo(self.handovers.update_item(Key={"handover_id": handover_id}, UpdateExpression="SET " + ", ".join(parts), ConditionExpression="attribute_exists(handover_id)", ExpressionAttributeNames=expr_names, ExpressionAttributeValues=expr_values, ReturnValues="ALL_NEW")["Attributes"])
        except self._ClientError as exc:
            if self._is_cond_fail(exc): return None
            raise

    def put_tracking(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.tracking.put_item(Item=_to_dynamo(item))
        return item

    def get_tracking_by_hash(self, token_hash: str) -> Optional[Dict[str, Any]]:
        item = self.tracking.get_item(Key={"tracking_token_hash": token_hash}).get("Item")
        return _from_dynamo(item) if item else None

    def list_tracking_by_emergency(self, emergency_id: str) -> List[Dict[str, Any]]:
        resp = self.tracking.query(IndexName="emergency-index", KeyConditionExpression=self._Key("emergency_id").eq(emergency_id))
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def put_notification(self, item: Dict[str, Any]) -> Dict[str, Any]:
        target_key = f"TARGET#{item.get('target_hospital_id') or item.get('target_role') or 'ALL'}"
        self.notifications.put_item(Item=_to_dynamo({"target_key": target_key, "created_at_id": f"{item['created_at']}#{item['notification_id']}", "entity_id": item.get("emergency_id") or "GLOBAL", **item}))
        return item

    def list_notifications(self, target_role: Optional[str] = None, target_hospital_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        keys = [f"TARGET#{target_hospital_id}"] if target_hospital_id else ([f"TARGET#{target_role}"] if target_role else [])
        keys.append("TARGET#ALL")
        seen, results = set(), []
        for tk in dict.fromkeys(keys):
            for raw in self.notifications.query(KeyConditionExpression=self._Key("target_key").eq(tk), ScanIndexForward=False, Limit=limit).get("Items", []):
                item = _from_dynamo(raw)
                if item.get("notification_id") not in seen:
                    seen.add(item.get("notification_id"))
                    results.append(item)
        results.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return results[:limit]

    def put_audit_log(self, item: Dict[str, Any]) -> Dict[str, Any]:
        self.audit.put_item(Item=_to_dynamo({"pk": f"AUDIT#{item['entity_id']}", "sk": f"{item['timestamp']}#{item['audit_id']}", "record_type": "AUDIT", **item}))
        return item

    def list_audit_logs(self, entity_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        if entity_id:
            resp = self.audit.query(KeyConditionExpression=self._Key("pk").eq(f"AUDIT#{entity_id}"), ScanIndexForward=False, Limit=limit)
        else:
            resp = self.audit.query(IndexName="record-type-sk-index", KeyConditionExpression=self._Key("record_type").eq("AUDIT"), ScanIndexForward=False, Limit=limit)
        return [_from_dynamo(i) for i in resp.get("Items", [])]

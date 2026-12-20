"""Database factory for Golden Hour 2.0 Shared Backend.

Selection order:
1. APP_MODE=cloud (without DYNAMODB_ENDPOINT_URL) -> AWS DynamoDB.
2. DYNAMODB_ENDPOINT_URL configured (e.g. http://localhost:8001) & reachable with tables -> DynamoDB Local.
3. Otherwise (or DB_BACKEND=sqlite) -> Shared Local SQLite (shared-backend/database/golden_hour_shared.db).
"""

import logging
import socket
from typing import Dict, Optional
from urllib.parse import urlparse

from app.config import Settings, load_settings
from app.database_base import BaseRepository
from app.local_sqlite_adapter import LocalSQLiteRepository
from app.utils.seed_data import get_sample_ambulances, get_sample_hospitals, get_sample_patients

logger = logging.getLogger("golden_hour.database")
_LOCAL_CACHE: Dict[str, LocalSQLiteRepository] = {}
_DYNAMO_CACHE: Dict[str, BaseRepository] = {}


def _is_reachable(endpoint_url: str, timeout: float = 1.0) -> bool:
    try:
        p = urlparse(endpoint_url)
        with socket.create_connection((p.hostname or "localhost", p.port or 8001), timeout=timeout):
            return True
    except OSError:
        return False


def reset_repository_cache() -> None:
    _LOCAL_CACHE.clear()
    _DYNAMO_CACHE.clear()


def _get_sqlite(settings: Settings) -> LocalSQLiteRepository:
    if settings.local_db_path not in _LOCAL_CACHE:
        repo = LocalSQLiteRepository(settings.local_db_path)
        if not repo.list_hospitals():
            for h in get_sample_hospitals():
                repo.put_hospital(h)
        if not repo.list_ambulances():
            for a in get_sample_ambulances():
                repo.put_ambulance(a)
        if not repo.list_patients():
            for pt in get_sample_patients():
                repo.put_patient(pt)
        _LOCAL_CACHE[settings.local_db_path] = repo
    return _LOCAL_CACHE[settings.local_db_path]


def get_repository(settings: Optional[Settings] = None) -> BaseRepository:
    s = settings or load_settings()
    if s.db_backend == "sqlite":
        return _get_sqlite(s)

    if s.dynamodb_endpoint_url:
        key = f"{s.dynamodb_endpoint_url}|{s.aws_region}|{s.hospitals_table}"
        if key in _DYNAMO_CACHE:
            return _DYNAMO_CACHE[key]
        if not _is_reachable(s.dynamodb_endpoint_url):
            logger.warning("DynamoDB Local at %s unreachable — using SQLite fallback.", s.dynamodb_endpoint_url)
            return _get_sqlite(s)
        try:
            from app.dynamodb_adapter import DynamoDBRepository
            repo = DynamoDBRepository(s)
            existing = {t.name for t in repo._resource.tables.all()}
            required = {s.hospitals_table, s.emergencies_table, s.referrals_table, s.ambulances_table, s.notifications_table, s.patients_table}
            if required - existing:
                logger.warning("DynamoDB Local missing tables (%s) — run shared-backend/database/init_dynamodb_local.py. Using SQLite fallback.", ", ".join(sorted(required - existing)))
                return _get_sqlite(s)
            _DYNAMO_CACHE[key] = repo
            return repo
        except Exception as exc:
            logger.warning("DynamoDB Local init failed (%s) — using SQLite fallback.", exc)
            return _get_sqlite(s)

    if s.app_mode == "cloud" or s.db_backend == "aws":
        key = f"aws|{s.aws_region}|{s.hospitals_table}"
        if key not in _DYNAMO_CACHE:
            from app.dynamodb_adapter import DynamoDBRepository
            _DYNAMO_CACHE[key] = DynamoDBRepository(s)
        return _DYNAMO_CACHE[key]

    return _get_sqlite(s)

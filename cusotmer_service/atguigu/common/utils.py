"""
@Author  :86729
@Time    :2026/12/11
@Desc    :
"""

import uuid
from datetime import datetime, timezone


def get_utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_uid() -> str:
    return str(uuid.uuid4())
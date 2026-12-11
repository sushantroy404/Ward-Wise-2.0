import base64
import json
from datetime import datetime
from typing import Optional, Tuple


def encode_feed_cursor(created_at: datetime, item_id: str) -> str:
    """Encode created_at ISO string and item_id into an opaque URL-safe base64 string."""
    payload = {
        "created_at": created_at.isoformat(),
        "id": item_id,
    }
    dumped = json.dumps(payload)
    return base64.urlsafe_b64encode(dumped.encode("utf-8")).decode("utf-8")


def decode_feed_cursor(cursor_str: str) -> Optional[Tuple[datetime, str]]:
    """Decode an opaque cursor into (created_at, item_id) tuple."""
    try:
        raw = base64.urlsafe_b64decode(cursor_str.encode("utf-8")).decode("utf-8")
        payload = json.loads(raw)
        dt = datetime.fromisoformat(payload["created_at"])
        item_id = payload["id"]
        return dt, item_id
    except Exception:
        return None

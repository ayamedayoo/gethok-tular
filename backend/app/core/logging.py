"""Log JSON dengan masking token dan koordinat mentah (PRD Bagian 13)."""
from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone

_BEARER = re.compile(r"(Bearer\s+)[A-Za-z0-9\-\._~\+/=|]+", re.I)
_SECRET_QS = re.compile(r"((?:secret_key|app_id|token|password)=)[^&\s\"']+", re.I)
_LATLNG_QS = re.compile(r"((?:lat|lng|lon)=)-?\d+(?:\.\d+)?", re.I)


def mask(text: str) -> str:
    text = _BEARER.sub(r"\1****", text)
    text = _SECRET_QS.sub(r"\1****", text)
    return _LATLNG_QS.sub(r"\1***", text)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": mask(record.getMessage()),
        }
        if record.exc_info:
            payload["exc"] = mask(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    # akses log uvicorn memuat query string (lat/lng) -> tetap lewat formatter yang sama
    for name in ("uvicorn", "uvicorn.access", "uvicorn.error", "httpx"):
        lg = logging.getLogger(name)
        lg.handlers[:] = [handler]
        lg.propagate = False

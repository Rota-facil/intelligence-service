import hmac
import os

from fastapi import Header, HTTPException


def validate_internal_api_key(x_internal_api_key: str | None = Header(default=None)) -> None:
    expected_key = os.environ.get("ROTA_FACIL_API_KEY", "050ec8ba-3db7-42ac-a235-1ca9f5bb3dfd")

    if not expected_key or not x_internal_api_key or not hmac.compare_digest(x_internal_api_key, expected_key):
        raise HTTPException(status_code=401, detail="Chave interna invalida")

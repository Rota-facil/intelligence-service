import hmac
import os

from fastapi import Header, HTTPException


def validate_internal_api_key(x_internal_api_key: str | None = Header(default=None)) -> None:
    expected_key = os.environ.get("INTELLIGENCE_INTERNAL_API_KEY")

    if not expected_key or not x_internal_api_key or not hmac.compare_digest(x_internal_api_key, expected_key):
        raise HTTPException(status_code=401, detail="Chave interna invalida")

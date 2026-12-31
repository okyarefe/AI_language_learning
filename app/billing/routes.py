from fastapi import APIRouter, Security
from fastapi.security import APIKeyHeader

from app.errors import ApiError, ErrorCode, error_responses

# Only documents the header for now. Issue #14 adds the real check.
revenuecat_authorization = APIKeyHeader(
    name="Authorization", scheme_name="RevenueCat authorization", auto_error=False
)

router = APIRouter(tags=["webhooks"], dependencies=[Security(revenuecat_authorization)])


@router.post(
    "/webhooks/revenuecat",
    responses=error_responses(ErrorCode.INVALID_TOKEN, ErrorCode.NOT_IMPLEMENTED),
)
def receive_revenuecat_event() -> None:
    """Receive subscription events. Only RevenueCat may call this."""
    raise ApiError(ErrorCode.NOT_IMPLEMENTED)

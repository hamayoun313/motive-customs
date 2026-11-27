import logging

from rest_framework.views import exception_handler as drf_handler

logger = logging.getLogger(__name__)


def exception_handler(exc, context):
    """Wrap DRF errors in a consistent {"error": {...}} envelope; never leak internals."""
    response = drf_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API error", exc_info=exc)
        return None
    detail = response.data
    message = None
    if isinstance(detail, dict) and "detail" in detail:
        message = str(detail["detail"])
        fields = {k: v for k, v in detail.items() if k != "detail"}
    elif isinstance(detail, dict):
        message = "Validation failed."
        fields = detail
    else:
        message = "Request failed."
        fields = {"non_field_errors": detail}
    response.data = {"error": {"status": response.status_code, "message": message, "fields": fields}}
    return response

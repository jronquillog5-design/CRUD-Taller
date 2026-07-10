import logging
import functools
from django.utils import timezone

logger = logging.getLogger(__name__)


def audit_action(action_name):
    def decorator(view_func):
        @functools.wraps(view_func)
        def wrapper(request, *args, **kwargs):
            logger.info(
                f"[AUDITORÍA] {action_name} | Usuario: {request.user} | "
                f"IP: {request.META.get('REMOTE_ADDR')} | Fecha: {timezone.now()}"
            )
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

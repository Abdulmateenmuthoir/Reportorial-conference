"""Sidebar data, so every dashboard template can draw the nav."""

from core.models import ContactMessage
from registration.models import Registration

from .registry import CONTENT


def nav(request):
    if not request.path.startswith('/dashboard/'):
        return {}
    if not (request.user.is_authenticated and request.user.is_staff):
        return {}
    return {
        'nav_content': [(slug, cfg['label']) for slug, cfg in CONTENT.items()],
        'nav_unhandled': ContactMessage.objects.filter(is_handled=False).count(),
        # The verification queue is the job the team comes here to do, so its
        # size belongs in the sidebar on every page.
        'nav_pending': Registration.objects.filter(status='pending').count(),
    }

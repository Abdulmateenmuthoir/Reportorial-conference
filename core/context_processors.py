from django.conf import settings


def site_settings(request):
    """Expose conference, donation and sponsorship details to every template."""
    return {
        'EVENT': settings.EVENT,
        'DONATION': settings.DONATION,
        'SPONSORSHIPS': settings.SPONSORSHIPS,
        'CAMP_DAYS': settings.CAMP_DAYS,
    }

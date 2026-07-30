from django.conf import settings


def site_settings(request):
    """Expose convention, payment and donation details to every template."""
    return {
        'COHIC': settings.COHIC,
        'PAYMENT': settings.PAYMENT,
        'DONATION': settings.DONATION,
        'CAMP_DAYS': settings.CAMP_DAYS,
        'MEAL_PERIODS': settings.MEAL_PERIODS,
    }

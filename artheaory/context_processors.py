from django.conf import settings
from django.utils import translation
from .cart_utils import cart_quantity_total
from .models import Category
from .translations import get_translations


def store_context(request):
    # Determine current language
    lang = request.session.get("django_language")
    if not lang:
        lang = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME, "fr")
    if lang not in ["fr", "ar"]:
        lang = "fr"

    is_rtl = (lang == "ar")
    t = get_translations(lang)

    return {
        "cart_count": cart_quantity_total(request.session.get("cart", {})),
        "nav_categories": Category.objects.filter(is_active=True)[:10],
        "store_phone": getattr(settings, "STORE_PHONE", "0600000000"),
        "store_phone_display": getattr(settings, "STORE_DISPLAY", "+212 600-000000"),
        "current_language": lang,
        "is_rtl": is_rtl,
        "t": t,
    }

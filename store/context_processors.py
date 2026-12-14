from .models import Category
from .services import get_or_create_cart


def store_context(request):
    """Provide global navigation categories and live cart item count to templates."""
    cart = get_or_create_cart(request)
    return {
        'nav_categories': Category.objects.all(),
        'cart_count': cart.total_items,
    }

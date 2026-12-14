from decimal import Decimal
import uuid
from django.db import transaction
from django.http import HttpRequest
from .models import Cart, CartItem, Order, OrderItem, Product

FREE_SHIPPING_THRESHOLD = Decimal('999.00')
STANDARD_SHIPPING_COST = Decimal('99.00')
TAX_RATE = Decimal('0.18')


class OrderProcessingError(Exception):
    """Raised when an order cannot be fulfilled (e.g. empty cart or insufficient stock)."""


def _ensure_session_key(request: HttpRequest) -> str:
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def get_or_create_cart(request: HttpRequest) -> Cart:
    """Return the active persistent Cart for the authenticated user or guest session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    session_key = _ensure_session_key(request)
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user=None)
    return cart


def get_cart_summary_data(cart: Cart) -> dict:
    """Calculate cart item count, subtotal, shipping, tax, and grand total."""
    subtotal = cart.subtotal
    totals = calculate_order_totals(subtotal)
    return {
        'total_items': cart.total_items,
        **totals,
    }


def calculate_order_totals(subtotal: Decimal) -> dict:
    """Compute shipping cost, estimated tax, and grand total from a subtotal."""
    subtotal = subtotal.quantize(Decimal('0.01'))
    if subtotal == Decimal('0.00'):
        shipping_cost = Decimal('0.00')
    elif subtotal >= FREE_SHIPPING_THRESHOLD:
        shipping_cost = Decimal('0.00')
    else:
        shipping_cost = STANDARD_SHIPPING_COST
    tax_amount = (subtotal * TAX_RATE).quantize(Decimal('0.01'))
    total_amount = (subtotal + shipping_cost + tax_amount).quantize(Decimal('0.01'))
    return {
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
        'tax_amount': tax_amount,
        'total_amount': total_amount,
        'free_shipping_threshold': FREE_SHIPPING_THRESHOLD,
        'free_shipping_remaining': max(Decimal('0.00'), (FREE_SHIPPING_THRESHOLD - subtotal).quantize(Decimal('0.01'))),
    }


def merge_session_cart_into_user(request: HttpRequest, user) -> None:
    """Merge guest session cart items into the user's persistent database cart on login."""
    session_key = request.session.session_key
    if not session_key:
        return
    guest_cart = Cart.objects.filter(session_key=session_key, user=None).first()
    if not guest_cart:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    with transaction.atomic():
        for guest_item in guest_cart.items.select_related('product'):
            if not guest_item.product.is_active or guest_item.product.stock <= 0:
                continue
            existing = CartItem.objects.filter(cart=user_cart, product=guest_item.product).first()
            target_qty = guest_item.quantity + (existing.quantity if existing else 0)
            capped_qty = min(target_qty, guest_item.product.stock)
            if existing:
                existing.quantity = capped_qty
                existing.save(update_fields=['quantity'])
            else:
                CartItem.objects.create(
                    cart=user_cart,
                    product=guest_item.product,
                    quantity=capped_qty,
                )
        guest_cart.delete()


def generate_order_number() -> str:
    """Generate a unique human-friendly order identifier."""
    return f'CA-{uuid.uuid4().hex[:8].upper()}'


def place_order(user, cart: Cart, form_data: dict) -> Order:
    """Atomically validate stock, create an Order with OrderItems, decrement stock, and clear cart."""
    with transaction.atomic():
        cart_items = list(cart.items.select_related('product').order_by('id'))
        if not cart_items:
            raise OrderProcessingError('Your shopping cart is empty.')

        product_ids = [item.product_id for item in cart_items]
        locked_products = {
            p.id: p
            for p in Product.objects.select_for_update().filter(id__in=product_ids)
        }

        subtotal = Decimal('0.00')
        for item in cart_items:
            product = locked_products.get(item.product_id)
            if not product or not product.is_active:
                raise OrderProcessingError(f'"{item.product.name}" is no longer available.')
            if item.quantity > product.stock:
                raise OrderProcessingError(
                    f'Only {product.stock} unit(s) of "{product.name}" left in stock.'
                )
            subtotal += product.price * item.quantity

        totals = calculate_order_totals(subtotal)
        order = Order.objects.create(
            order_number=generate_order_number(),
            user=user,
            full_name=form_data['full_name'],
            email=form_data['email'],
            phone=form_data['phone'],
            address_line=form_data['address_line'],
            city=form_data['city'],
            state=form_data['state'],
            postal_code=form_data['postal_code'],
            country=form_data['country'],
            payment_method=form_data['payment_method'],
            status=Order.STATUS_PROCESSING,
            subtotal=totals['subtotal'],
            shipping_cost=totals['shipping_cost'],
            tax_amount=totals['tax_amount'],
            total_amount=totals['total_amount'],
            notes=form_data.get('notes', ''),
        )

        order_items = []
        for item in cart_items:
            product = locked_products[item.product_id]
            order_items.append(
                OrderItem(
                    order=order,
                    product=product,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=item.quantity,
                )
            )
            product.stock -= item.quantity
            product.save(update_fields=['stock'])

        OrderItem.objects.bulk_create(order_items)
        cart.items.all().delete()
        return order

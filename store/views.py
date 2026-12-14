from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, RegistrationForm
from .models import CartItem, Category, Order, Product
from .services import (
    OrderProcessingError,
    get_cart_summary_data,
    get_or_create_cart,
    merge_session_cart_into_user,
    place_order,
)


def _is_ajax(request: HttpRequest) -> bool:
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


def _safe_redirect_target(request: HttpRequest, fallback: str = 'store:product_list') -> str:
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return next_url
    return fallback


def _parse_quantity(raw_value, default: int = 1) -> int:
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return default


def product_list(request: HttpRequest) -> HttpResponse:
    """Render the main storefront product catalog with search, category filter, and sorting."""
    products = Product.objects.filter(is_active=True).select_related('category')
    categories = Category.objects.all()

    active_category_slug = request.GET.get('category', '').strip()
    search_query = request.GET.get('q', '').strip()
    sort_by = request.GET.get('sort', 'featured').strip()

    active_category = None
    if active_category_slug:
        active_category = get_object_or_404(Category, slug=active_category_slug)
        products = products.filter(category=active_category)

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(short_description__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    sort_map = {
        'featured': ('-created_at', 'name'),
        'price_asc': ('price', 'name'),
        'price_desc': ('-price', 'name'),
        'rating': ('-rating', 'name'),
        'newest': ('-created_at',),
    }
    order_fields = sort_map.get(sort_by, sort_map['featured'])
    products = products.order_by(*order_fields)

    context = {
        'products': products,
        'categories': categories,
        'active_category': active_category,
        'search_query': search_query,
        'sort_by': sort_by,
        'total_results': products.count(),
    }
    return render(request, 'store/product_list.html', context)


def product_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Render a dedicated product details page with specs and related items."""
    product = get_object_or_404(
        Product.objects.select_related('category'),
        slug=slug,
        is_active=True,
    )
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(id=product.id)
        .order_by('-rating')[:4]
    )
    context = {
        'product': product,
        'related_products': related_products,
    }
    return render(request, 'store/product_detail.html', context)


def cart_detail(request: HttpRequest) -> HttpResponse:
    """Render the shopping cart page with line items and calculated totals."""
    cart = get_or_create_cart(request)
    items = cart.items.select_related('product', 'product__category').order_by('id')
    summary = get_cart_summary_data(cart)
    return render(
        request,
        'store/cart.html',
        {
            'cart': cart,
            'items': items,
            'summary': summary,
        },
    )


@require_POST
def cart_add(request: HttpRequest, product_id: int) -> HttpResponse:
    """Add a product quantity to the user's or guest's shopping cart."""
    product = get_object_or_404(Product, id=product_id, is_active=True)
    quantity = _parse_quantity(request.POST.get('quantity'), default=1)
    if quantity < 1:
        quantity = 1

    if product.stock <= 0:
        msg = f'"{product.name}" is currently out of stock.'
        if _is_ajax(request):
            return JsonResponse({'ok': False, 'error': msg}, status=400)
        messages.error(request, msg)
        return redirect('store:product_detail', slug=product.slug)

    cart = get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': min(quantity, product.stock)},
    )
    if not created:
        new_qty = min(cart_item.quantity + quantity, product.stock)
        if new_qty == cart_item.quantity and cart_item.quantity >= product.stock:
            msg = f'Maximum available stock ({product.stock}) for "{product.name}" is already in your cart.'
            if _is_ajax(request):
                return JsonResponse({'ok': False, 'error': msg}, status=400)
            messages.warning(request, msg)
            return redirect('store:cart_detail')
        cart_item.quantity = new_qty
        cart_item.save(update_fields=['quantity'])

    summary = get_cart_summary_data(cart)
    msg = f'Added {product.name} to your cart.'
    if _is_ajax(request):
        return JsonResponse({
            'ok': True,
            'message': msg,
            'cart_count': summary['total_items'],
            'item_quantity': cart_item.quantity,
            'subtotal': str(summary['subtotal']),
        })
    messages.success(request, msg)
    next_url = request.POST.get('next')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('store:cart_detail')


@require_POST
def cart_update(request: HttpRequest, item_id: int) -> HttpResponse:
    """Update a cart item's quantity (or delete it if quantity <= 0)."""
    cart = get_or_create_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    quantity = _parse_quantity(request.POST.get('quantity'), default=cart_item.quantity)

    removed = False
    warning = None
    if quantity <= 0:
        product_name = cart_item.product.name
        cart_item.delete()
        removed = True
        msg = f'Removed "{product_name}" from your cart.'
        line_total = '0.00'
    else:
        if quantity > cart_item.product.stock:
            quantity = cart_item.product.stock
            warning = f'Adjusted to available stock ({cart_item.product.stock}).'
        cart_item.quantity = quantity
        cart_item.save(update_fields=['quantity'])
        msg = warning or f'Updated "{cart_item.product.name}" quantity.'
        line_total = str(cart_item.line_total)

    summary = get_cart_summary_data(cart)
    if _is_ajax(request):
        return JsonResponse({
            'ok': True,
            'removed': removed,
            'message': msg,
            'quantity': 0 if removed else cart_item.quantity,
            'line_total': line_total,
            'cart_count': summary['total_items'],
            'subtotal': str(summary['subtotal']),
            'shipping_cost': str(summary['shipping_cost']),
            'tax_amount': str(summary['tax_amount']),
            'total_amount': str(summary['total_amount']),
            'free_shipping_remaining': str(summary['free_shipping_remaining']),
        })
    if warning:
        messages.warning(request, msg)
    else:
        messages.success(request, msg)
    return redirect('store:cart_detail')


@require_POST
def cart_remove(request: HttpRequest, item_id: int) -> HttpResponse:
    """Remove an item from the shopping cart."""
    cart = get_or_create_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    name = cart_item.product.name
    cart_item.delete()

    summary = get_cart_summary_data(cart)
    msg = f'Removed "{name}" from your cart.'
    if _is_ajax(request):
        return JsonResponse({
            'ok': True,
            'removed': True,
            'message': msg,
            'cart_count': summary['total_items'],
            'subtotal': str(summary['subtotal']),
            'shipping_cost': str(summary['shipping_cost']),
            'tax_amount': str(summary['tax_amount']),
            'total_amount': str(summary['total_amount']),
            'free_shipping_remaining': str(summary['free_shipping_remaining']),
        })
    messages.info(request, msg)
    return redirect('store:cart_detail')


@login_required
def checkout(request: HttpRequest) -> HttpResponse:
    """Display checkout form and process customer order placement atomically."""
    cart = get_or_create_cart(request)
    items = list(cart.items.select_related('product').order_by('id'))
    if not items:
        messages.info(request, 'Your cart is empty. Add products before checking out.')
        return redirect('store:product_list')

    summary = get_cart_summary_data(cart)
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                order = place_order(request.user, cart, form.cleaned_data)
            except OrderProcessingError as exc:
                messages.error(request, str(exc))
                return redirect('store:cart_detail')
            messages.success(request, f'Order {order.order_number} confirmed!')
            return redirect('store:order_detail', order_number=order.order_number)
    else:
        full_name = f'{request.user.first_name} {request.user.last_name}'.strip() or request.user.username
        form = CheckoutForm(initial={
            'full_name': full_name,
            'email': request.user.email,
        })

    return render(
        request,
        'store/checkout.html',
        {
            'form': form,
            'items': items,
            'summary': summary,
        },
    )


@login_required
def order_list(request: HttpRequest) -> HttpResponse:
    """Show the logged-in user's past and active orders."""
    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    return render(request, 'store/order_list.html', {'orders': orders})


@login_required
def order_detail(request: HttpRequest, order_number: str) -> HttpResponse:
    """Show order confirmation and itemized receipt for an order owned by the user."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        order_number=order_number,
        user=request.user,
    )
    return render(request, 'store/order_detail.html', {'order': order})


def register_view(request: HttpRequest) -> HttpResponse:
    """Register a new customer account, sign them in, and preserve their guest cart."""
    if request.user.is_authenticated:
        return redirect('store:product_list')

    next_url = _safe_redirect_target(request)
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.first_name = form.cleaned_data['first_name'].strip()
            user.last_name = form.cleaned_data['last_name'].strip()
            user.save()
            merge_session_cart_into_user(request, user)
            login(request, user)
            messages.success(request, f'Welcome to CodeAlpha Store, {user.first_name or user.username}!')
            return redirect(next_url)
    else:
        form = RegistrationForm()

    return render(request, 'store/register.html', {'form': form, 'next': request.GET.get('next', '')})


def login_view(request: HttpRequest) -> HttpResponse:
    """Authenticate an existing customer and merge any guest cart items."""
    if request.user.is_authenticated:
        return redirect('store:product_list')

    next_url = _safe_redirect_target(request)
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            merge_session_cart_into_user(request, user)
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return redirect(next_url)
    else:
        form = AuthenticationForm(request)

    return render(request, 'store/login.html', {'form': form, 'next': request.GET.get('next', '')})


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    """Sign out the current customer."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('store:product_list')

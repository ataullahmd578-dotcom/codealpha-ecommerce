from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Cart, CartItem, Category, Order, Product
from .templatetags.currency import inr


class StorefrontFlowTests(TestCase):
    def setUp(self):
        self.cat_audio = Category.objects.create(
            name='Audio',
            slug='audio',
            description='Audio gear',
        )
        self.cat_desk = Category.objects.create(
            name='Workspace',
            slug='workspace',
            description='Desk gear',
        )
        self.headphones = Product.objects.create(
            category=self.cat_audio,
            name='Studio Headphones',
            slug='studio-headphones',
            sku='SKU-100',
            short_description='Crisp wireless headphones',
            description='Detailed studio sound with ANC.',
            price=Decimal('1200.00'),
            compare_at_price=Decimal('1500.00'),
            stock=5,
            specs={'Battery': '40h'},
        )
        self.lamp = Product.objects.create(
            category=self.cat_desk,
            name='Desk Lamp',
            slug='desk-lamp',
            sku='SKU-200',
            short_description='Warm LED task lamp',
            description='Dimmable desk light.',
            price=Decimal('450.00'),
            stock=2,
        )
        self.out_of_stock = Product.objects.create(
            category=self.cat_desk,
            name='Sold Out Stand',
            slug='sold-out-stand',
            sku='SKU-300',
            short_description='Aluminum stand',
            description='Currently out of stock.',
            price=Decimal('35.00'),
            stock=0,
        )

    def test_product_list_filters_search_and_detail(self):
        resp = self.client.get(reverse('store:product_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Studio Headphones')
        self.assertContains(resp, 'Desk Lamp')

        cat_resp = self.client.get(reverse('store:product_list'), {'category': 'audio'})
        self.assertContains(cat_resp, 'Studio Headphones')
        self.assertNotContains(cat_resp, 'Desk Lamp')

        search_resp = self.client.get(reverse('store:product_list'), {'q': 'Lamp'})
        self.assertContains(search_resp, 'Desk Lamp')
        self.assertNotContains(search_resp, 'Studio Headphones')

        detail_resp = self.client.get(
            reverse('store:product_detail', kwargs={'slug': self.headphones.slug})
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, '40h')
        self.assertContains(detail_resp, 'Save 20%')

    def test_guest_cart_ajax_add_update_remove(self):
        add_url = reverse('store:cart_add', kwargs={'product_id': self.lamp.id})
        resp = self.client.post(
            add_url,
            {'quantity': 1},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['cart_count'], 1)

        cart = Cart.objects.get()
        item = CartItem.objects.get(cart=cart, product=self.lamp)
        update_url = reverse('store:cart_update', kwargs={'item_id': item.id})

        # Trying to set quantity higher than stock caps at available stock (2)
        upd_resp = self.client.post(
            update_url,
            {'quantity': 10},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(upd_resp.status_code, 200)
        upd_json = upd_resp.json()
        self.assertEqual(upd_json['quantity'], 2)
        self.assertEqual(upd_json['subtotal'], '900.00')
        self.assertEqual(upd_json['shipping_cost'], '99.00')

        # Out of stock product rejected
        oos_resp = self.client.post(
            reverse('store:cart_add', kwargs={'product_id': self.out_of_stock.id}),
            {'quantity': 1},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(oos_resp.status_code, 400)

        # Remove item
        rem_resp = self.client.post(
            reverse('store:cart_remove', kwargs={'item_id': item.id}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(rem_resp.status_code, 200)
        self.assertEqual(rem_resp.json()['cart_count'], 0)

    def test_guest_cart_merges_on_register_and_checkout_creates_order(self):
        # Add 1 headphone as guest
        self.client.post(
            reverse('store:cart_add', kwargs={'product_id': self.headphones.id}),
            {'quantity': 1},
        )
        self.assertEqual(Cart.objects.count(), 1)

        # Register new user with next=/checkout/
        reg_resp = self.client.post(
            f"{reverse('store:register')}?next=/checkout/",
            {
                'username': 'alexdev',
                'first_name': 'Alex',
                'last_name': 'Rivera',
                'email': 'alex@example.com',
                'password1': 'StrongPass!2026',
                'password2': 'StrongPass!2026',
            },
        )
        self.assertRedirects(reg_resp, reverse('store:checkout'))

        user = User.objects.get(username='alexdev')
        user_cart = Cart.objects.get(user=user)
        self.assertEqual(user_cart.total_items, 1)

        # Place order
        checkout_resp = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Alex Rivera',
                'email': 'alex@example.com',
                'phone': '555-0199',
                'address_line': '42 Market Street',
                'city': 'Austin',
                'state': 'TX',
                'postal_code': '78701',
                'country': 'USA',
                'payment_method': Order.PAYMENT_CARD,
                'notes': 'Leave at front desk',
            },
        )
        order = Order.objects.get(user=user)
        self.assertRedirects(
            checkout_resp,
            reverse('store:order_detail', kwargs={'order_number': order.order_number}),
        )

        # Verify totals (1200.00 >= 999 -> free shipping; 18% GST = 216.00; total = 1416.00)
        self.assertEqual(order.subtotal, Decimal('1200.00'))
        self.assertEqual(order.shipping_cost, Decimal('0.00'))
        self.assertEqual(order.tax_amount, Decimal('216.00'))
        self.assertEqual(order.total_amount, Decimal('1416.00'))
        self.assertEqual(order.items.count(), 1)

        # Stock decremented and cart cleared
        self.headphones.refresh_from_db()
        self.assertEqual(self.headphones.stock, 4)
        self.assertEqual(user_cart.total_items, 0)

        # Another user cannot view this order
        User.objects.create_user(username='otheruser', password='OtherPass!2026')
        self.client.logout()
        self.client.login(username='otheruser', password='OtherPass!2026')
        forbidden_resp = self.client.get(
            reverse('store:order_detail', kwargs={'order_number': order.order_number})
        )
        self.assertEqual(forbidden_resp.status_code, 404)

    def test_inr_currency_formatting(self):
        self.assertEqual(inr(Decimal('8999.00')), '₹8,999.00')
        self.assertEqual(inr(Decimal('124999.50')), '₹1,24,999.50')
        self.assertEqual(inr(Decimal('99.00')), '₹99.00')

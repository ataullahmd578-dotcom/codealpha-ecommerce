from decimal import Decimal
from django.core.management.base import BaseCommand
from store.models import Category, Product

CATEGORIES = [
    {
        'name': 'Audio & Acoustics',
        'slug': 'audio-acoustics',
        'description': 'Studio headphones, wireless earbuds, and desktop speakers.',
    },
    {
        'name': 'Workspace & Tech',
        'slug': 'workspace-tech',
        'description': 'Mechanical keyboards, ergonomic mice, and USB-C hubs.',
    },
    {
        'name': 'Everyday Carry',
        'slug': 'everyday-carry',
        'description': 'Minimalist backpacks, insulated flasks, and tech sleeves.',
    },
    {
        'name': 'Smart Living',
        'slug': 'smart-living',
        'description': 'Desk lamps, smart chargers, and ambient home essentials.',
    },
]

PRODUCTS = [
    {
        'category_slug': 'audio-acoustics',
        'name': 'Aether Studio Wireless Headphones',
        'slug': 'aether-studio-wireless-headphones',
        'sku': 'CA-AUD-101',
        'short_description': 'Hybrid active noise cancelling over-ear headphones with 45h battery.',
        'description': (
            'Engineered with custom 40mm beryllium-coated drivers, the Aether Studio '
            'headphones deliver crisp studio clarity with adaptive noise cancellation. '
            'Memory-foam protein leather earcups stay comfortable through long coding '
            'and listening sessions, while multipoint Bluetooth 5.3 switches seamlessly '
            'between laptop and phone.'
        ),
        'price': Decimal('8999.00'),
        'compare_at_price': Decimal('11999.00'),
        'stock': 18,
        'image_path': 'images/products/headphones.jpg',
        'badge': 'Bestseller',
        'rating': Decimal('4.9'),
        'specs': {
            'Driver': '40mm Dynamic',
            'Battery Life': '45 Hours (ANC On)',
            'Connectivity': 'Bluetooth 5.3 + USB-C Audio',
            'Weight': '254 g',
        },
    },
    {
        'category_slug': 'audio-acoustics',
        'name': 'Pulse Mini Bluetooth Speaker',
        'slug': 'pulse-mini-bluetooth-speaker',
        'sku': 'CA-AUD-102',
        'short_description': '360-degree anodized aluminum speaker with deep passive bass radiator.',
        'description': (
            'Compact enough for any desk or weekend bag, Pulse Mini fills the room with '
            'balanced 360-degree acoustics. Built with IPX7 water resistance and a machined '
            'aluminum shell, it pairs two units into true stereo in seconds.'
        ),
        'price': Decimal('3499.00'),
        'compare_at_price': Decimal('4299.00'),
        'stock': 24,
        'image_path': 'images/products/speaker.jpg',
        'badge': 'Save 19%',
        'rating': Decimal('4.7'),
        'specs': {
            'Output': '20W RMS',
            'Water Resistance': 'IPX7',
            'Battery Life': '16 Hours',
            'Charging': 'USB-C Fast Charge',
        },
    },
    {
        'category_slug': 'workspace-tech',
        'name': 'KeyCraft 75% Mechanical Keyboard',
        'slug': 'keycraft-75-mechanical-keyboard',
        'sku': 'CA-WRK-201',
        'short_description': 'Hot-swappable gasket-mount keyboard with PBT keycaps and tri-mode wireless.',
        'description': (
            'Designed for developers and writers, the KeyCraft 75% features a CNC aluminum '
            'frame, double-shot PBT keycaps, and pre-lubed tactile switches on a cushioned '
            'gasket mount. Connect via 2.4GHz dongle, Bluetooth 5.1, or braided USB-C cable.'
        ),
        'price': Decimal('6499.00'),
        'compare_at_price': Decimal('7999.00'),
        'stock': 14,
        'image_path': 'images/products/keyboard.jpg',
        'badge': 'Top Rated',
        'rating': Decimal('4.9'),
        'specs': {
            'Layout': '75% Compact (84 Keys)',
            'Switches': 'Hot-Swappable Tactile',
            'Keycaps': 'Double-Shot PBT',
            'Battery': '4000 mAh',
        },
    },
    {
        'category_slug': 'workspace-tech',
        'name': 'Glide Pro Ergonomic Mouse',
        'slug': 'glide-pro-ergonomic-mouse',
        'sku': 'CA-WRK-202',
        'short_description': 'Sculpted wireless mouse with magnetic fast-scroll wheel and 8000 DPI sensor.',
        'description': (
            'Reduce wrist strain with a natural 30-degree contour and whisper-quiet switches. '
            'Glide Pro tracks reliably on glass and wood surfaces, stores three host profiles, '
            'and charges a full day of power in just three minutes over USB-C.'
        ),
        'price': Decimal('2999.00'),
        'compare_at_price': None,
        'stock': 30,
        'image_path': 'images/products/mouse.jpg',
        'badge': 'New',
        'rating': Decimal('4.8'),
        'specs': {
            'Sensor': '8000 DPI Optical',
            'Buttons': '6 Programmable',
            'Battery Life': '70 Days',
            'Weight': '98 g',
        },
    },
    {
        'category_slug': 'workspace-tech',
        'name': 'DockOne 8-in-1 USB-C Hub',
        'slug': 'dockone-8in1-usbc-hub',
        'sku': 'CA-WRK-203',
        'short_description': '4K 60Hz HDMI, 100W Power Delivery, Gigabit Ethernet, and SD card reader.',
        'description': (
            'Expand a single laptop port into a full workstation. DockOne packs dual 10Gbps '
            'USB-A ports, 4K60 HDMI, SD/microSD slots, Gigabit Ethernet, and 100W pass-through '
            'charging into a thermally optimized aluminum unibody.'
        ),
        'price': Decimal('2499.00'),
        'compare_at_price': Decimal('3199.00'),
        'stock': 40,
        'image_path': 'images/products/hub.jpg',
        'badge': '',
        'rating': Decimal('4.6'),
        'specs': {
            'Video Output': 'HDMI 4K @ 60Hz',
            'Power Delivery': 'Up to 100W PD',
            'Data Transfer': '10 Gbps USB 3.2',
            'Material': 'Anodized Aluminum',
        },
    },
    {
        'category_slug': 'everyday-carry',
        'name': 'Nomad 22L Tech Backpack',
        'slug': 'nomad-22l-tech-backpack',
        'sku': 'CA-EDC-301',
        'short_description': 'Weatherproof ballistic nylon commuter pack with suspended 16" laptop sleeve.',
        'description': (
            'Built for daily commutes and weekend flights, Nomad organizes chargers, notebooks, '
            'and a 16-inch laptop inside a clean clamshell profile. Water-repellent YKK zippers '
            'and breathable back padding keep essentials protected and comfortable.'
        ),
        'price': Decimal('4499.00'),
        'compare_at_price': Decimal('5499.00'),
        'stock': 12,
        'image_path': 'images/products/backpack.jpg',
        'badge': 'Popular',
        'rating': Decimal('4.8'),
        'specs': {
            'Capacity': '22 Liters',
            'Laptop Fit': 'Up to 16 inches',
            'Shell': '1680D Ballistic Nylon',
            'Weight': '920 g',
        },
    },
    {
        'category_slug': 'everyday-carry',
        'name': 'ThermoPure Insulated Flask 750ml',
        'slug': 'thermopure-insulated-flask-750ml',
        'sku': 'CA-EDC-302',
        'short_description': 'Double-wall vacuum stainless flask keeping drinks cold 24h or hot 12h.',
        'description': (
            'Crafted from food-grade 18/8 stainless steel with a matte powder-coat finish, '
            'ThermoPure prevents condensation on your desk and fits standard cup holders '
            'with a leakproof chug cap.'
        ),
        'price': Decimal('1199.00'),
        'compare_at_price': None,
        'stock': 50,
        'image_path': 'images/products/flask.jpg',
        'badge': '',
        'rating': Decimal('4.7'),
        'specs': {
            'Volume': '750 ml (25 oz)',
            'Material': '18/8 Stainless Steel',
            'Insulation': '24h Cold / 12h Hot',
            'BPA Free': 'Yes',
        },
    },
    {
        'category_slug': 'smart-living',
        'name': 'Lumen Arc Architectural Desk Lamp',
        'slug': 'lumen-arc-architectural-desk-lamp',
        'sku': 'CA-SMR-401',
        'short_description': 'CRI 95+ eye-care LED task lamp with stepless dimming and color temperature.',
        'description': (
            'Illuminate your workspace without screen glare. Lumen Arc combines an asymmetric '
            'optical diffuser with touch controls for brightness (10%-100%) and color warmth '
            '(2700K-6000K), plus an integrated wireless phone pad in the weighted base.'
        ),
        'price': Decimal('3999.00'),
        'compare_at_price': Decimal('4999.00'),
        'stock': 16,
        'image_path': 'images/products/lamp.jpg',
        'badge': 'Editor Pick',
        'rating': Decimal('4.9'),
        'specs': {
            'Color Accuracy': 'CRI 95+',
            'Color Temp': '2700K - 6000K',
            'Wireless Pad': '15W Qi',
            'Finish': 'Matte Slate Aluminum',
        },
    },
]


class Command(BaseCommand):
    help = 'Seed initial categories and products for the CodeAlpha e-commerce store.'

    def handle(self, *args, **options):
        cat_map = {}
        for cat_data in CATEGORIES:
            cat, _ = Category.objects.update_or_create(
                slug=cat_data['slug'],
                defaults={
                    'name': cat_data['name'],
                    'description': cat_data['description'],
                },
            )
            cat_map[cat.slug] = cat

        for prod_data in PRODUCTS:
            category = cat_map[prod_data['category_slug']]
            Product.objects.update_or_create(
                sku=prod_data['sku'],
                defaults={
                    'category': category,
                    'name': prod_data['name'],
                    'slug': prod_data['slug'],
                    'short_description': prod_data['short_description'],
                    'description': prod_data['description'],
                    'price': prod_data['price'],
                    'compare_at_price': prod_data['compare_at_price'],
                    'stock': prod_data['stock'],
                    'image_path': prod_data['image_path'],
                    'badge': prod_data['badge'],
                    'rating': prod_data['rating'],
                    'specs': prod_data['specs'],
                    'is_active': True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {Category.objects.count()} categories and {Product.objects.count()} products.'
            )
        )

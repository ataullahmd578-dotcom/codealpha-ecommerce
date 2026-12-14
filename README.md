# CodeAlpha E-Commerce Store

Full-stack e-commerce web application built with **HTML, CSS, JavaScript**, **Django (Python)**, and **SQLite**.

## Features

- **Product Listings**: Responsive storefront catalog with category filtering, keyword search, price/rating sorting, badges, and stock status.
- **Product Details Page**: Full product specs table, pricing & discount tags, stock indicator, quantity stepper, and related products.
- **Shopping Cart**: Database-backed cart for logged-in users and session-backed cart for guests (automatically merged on login/register), with live AJAX quantity updates, item removal, and shipping/tax calculation.
- **User Registration & Login**: Account creation, sign-in, sign-out, password validation, and CSRF protection.
- **Order Processing**: Checkout form with shipping and payment selection, atomic order placement (`Order` + `OrderItem`), inventory stock deduction, order confirmation receipt, and order history.
- **Database & Admin**: SQLite database with Django ORM models (`Category`, `Product`, `Cart`, `CartItem`, `Order`, `OrderItem`) registered in Django Admin.

## Quick Start

```powershell
cd C:\Users\Soyel\.gemini\antigravity\scratch\codealpha-ecommerce
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_store
.\.venv\Scripts\python.exe manage.py runserver
```

Then open `http://127.0.0.1:8000/` in your browser.

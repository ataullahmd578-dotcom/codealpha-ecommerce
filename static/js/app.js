(function () {
  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) {
      return parts.pop().split(';').shift();
    }
    return '';
  }

  function showToast(message, isError = false, actionHref = '', actionLabel = '') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast${isError ? ' toast-error' : ''}`;

    const text = document.createElement('span');
    text.textContent = message;
    toast.appendChild(text);

    if (actionHref && actionLabel) {
      const link = document.createElement('a');
      link.href = actionHref;
      link.textContent = actionLabel;
      toast.appendChild(link);
    }

    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3200);
  }

  function updateCartBadge(count) {
    const badge = document.getElementById('cart-count-badge');
    if (badge) {
      badge.textContent = count;
    }
  }

  function formatINR(value) {
    const num = Number(value);
    if (Number.isNaN(num)) return '₹0.00';
    return '₹' + num.toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  }

  function updateCartSummaryDOM(data) {
    const map = {
      'summary-subtotal': formatINR(data.subtotal),
      'summary-shipping': parseFloat(data.shipping_cost) === 0 ? 'Free' : formatINR(data.shipping_cost),
      'summary-tax': formatINR(data.tax_amount),
      'summary-total': formatINR(data.total_amount),
    };
    Object.entries(map).forEach(([id, val]) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    });

    const notice = document.getElementById('shipping-notice');
    if (notice && data.free_shipping_remaining !== undefined) {
      const remaining = parseFloat(data.free_shipping_remaining);
      notice.textContent =
        remaining > 0
          ? `Add ${formatINR(data.free_shipping_remaining)} more for free shipping.`
          : 'You unlocked free standard shipping!';
    }
  }

  // AJAX Add-to-Cart forms
  document.querySelectorAll('.js-add-to-cart').forEach((form) => {
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const submitBtn = form.querySelector('button[type="submit"]');
      const originalText = submitBtn ? submitBtn.textContent : '';
      if (submitBtn) submitBtn.disabled = true;

      try {
        const response = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCookie('csrftoken'),
          },
          body: new FormData(form),
        });
        const data = await response.json();
        if (!response.ok || !data.ok) {
          showToast(data.error || 'Could not add item to cart.', true);
          return;
        }
        updateCartBadge(data.cart_count);
        showToast(data.message, false, '/cart/', 'View Cart');
        if (submitBtn) {
          submitBtn.textContent = 'Added ✓';
          setTimeout(() => {
            submitBtn.textContent = originalText;
          }, 1100);
        }
      } catch (err) {
        form.submit();
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  });

  // Quantity stepper buttons (Product Detail + Cart)
  document.querySelectorAll('.js-qty-stepper').forEach((stepper) => {
    const input = stepper.querySelector('input[name="quantity"]');
    const dec = stepper.querySelector('.js-qty-dec');
    const inc = stepper.querySelector('.js-qty-inc');
    if (!input) return;

    const min = parseInt(input.min || '1', 10);
    const max = parseInt(input.max || '999', 10);

    if (dec) {
      dec.addEventListener('click', () => {
        const next = Math.max(min, parseInt(input.value || '1', 10) - 1);
        input.value = next;
        input.dispatchEvent(new Event('change', { bubbles: true }));
      });
    }
    if (inc) {
      inc.addEventListener('click', () => {
        const next = Math.min(max, parseInt(input.value || '1', 10) + 1);
        input.value = next;
        input.dispatchEvent(new Event('change', { bubbles: true }));
      });
    }
  });

  // Live Cart Update & Remove
  document.querySelectorAll('.js-cart-update-form').forEach((form) => {
    const input = form.querySelector('input[name="quantity"]');
    if (!input) return;

    input.addEventListener('change', async () => {
      const row = form.closest('.cart-item-row');
      try {
        const response = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCookie('csrftoken'),
          },
          body: new FormData(form),
        });
        const data = await response.json();
        if (!data.ok) return;

        updateCartBadge(data.cart_count);
        updateCartSummaryDOM(data);

        if (data.removed && row) {
          row.remove();
          if (data.cart_count === 0) window.location.reload();
        } else if (row) {
          input.value = data.quantity;
          const lineEl = row.querySelector('.js-line-total');
          if (lineEl) lineEl.textContent = formatINR(data.line_total);
        }
        showToast(data.message);
      } catch (err) {
        form.submit();
      }
    });
  });

  document.querySelectorAll('.js-cart-remove-form').forEach((form) => {
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const row = form.closest('.cart-item-row');
      try {
        const response = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCookie('csrftoken'),
          },
          body: new FormData(form),
        });
        const data = await response.json();
        if (!data.ok) return;
        updateCartBadge(data.cart_count);
        updateCartSummaryDOM(data);
        if (row) row.remove();
        showToast(data.message);
        if (data.cart_count === 0) window.location.reload();
      } catch (err) {
        form.submit();
      }
    });
  });

  // Dismissable flash alerts
  document.querySelectorAll('.alert-close').forEach((btn) => {
    btn.addEventListener('click', () => {
      const alert = btn.closest('.alert');
      if (alert) alert.remove();
    });
  });
})();

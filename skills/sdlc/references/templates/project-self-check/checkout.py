def shipping_fee(subtotal):
    """Return the domestic shipping fee in whole currency units."""
    return 0 if subtotal >= 50 else 5

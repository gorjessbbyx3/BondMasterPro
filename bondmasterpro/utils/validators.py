"""Validation utility functions."""

import re
from typing import Optional


def validate_isin(isin: str) -> bool:
    """Validate an ISIN (International Securities Identification Number).

    ISIN format: 2 letter country code + 9 alphanumeric characters + 1 check digit
    """
    if not isinstance(isin, str):
        return False
    if len(isin) != 12:
        return False
    if not re.match(r'^[A-Z]{2}[A-Z0-9]{9}[0-9]$', isin):
        return False

    # Luhn checksum validation
    digits = ""
    for char in isin:
        if char.isdigit():
            digits += char
        else:
            digits += str(ord(char) - 55)

    total = 0
    for i, digit in enumerate(reversed(digits)):
        n = int(digit)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n

    return total % 10 == 0


def validate_coupon_rate(rate: float) -> bool:
    """Validate a coupon rate is within reasonable bounds."""
    return isinstance(rate, (int, float)) and 0 <= rate <= 1.0


def validate_price(price: float) -> bool:
    """Validate a bond price is positive and within reasonable bounds."""
    return isinstance(price, (int, float)) and 0 < price <= 10000


def validate_quantity(quantity: int) -> bool:
    """Validate a trade quantity is a positive integer."""
    return isinstance(quantity, int) and quantity > 0


def validate_currency_code(code: str) -> bool:
    """Validate an ISO 4217 currency code."""
    if not isinstance(code, str):
        return False
    return bool(re.match(r'^[A-Z]{3}$', code))


def sanitize_trade_notes(notes: str, max_length: int = 500) -> str:
    """Sanitize trade notes by stripping dangerous content."""
    if not isinstance(notes, str):
        return ""
    # Remove control characters
    cleaned = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', notes)
    return cleaned[:max_length]

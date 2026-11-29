"""Simulated payment gateway.

No real money moves. The gateway behaves like a sandbox: specific test values
are declined so failure flows can be exercised from the UI.

Security: full card numbers and CVVs are only held in memory for validation
and are never persisted or logged. Orders store a masked summary only.
"""

import secrets
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

BANKS: dict[str, str] = {
    "SBI": "State Bank of India",
    "HDFC": "HDFC Bank",
    "ICICI": "ICICI Bank",
    "AXIS": "Axis Bank",
    "KOTAK": "Kotak Mahindra Bank",
    "PNB": "Punjab National Bank",
    "BOB": "Bank of Baroda",
    "YES": "Yes Bank",
}

METHOD_LABELS: dict[str, str] = {
    "wallet": "ShopKart Wallet",
    "upi": "UPI",
    "card": "Credit / Debit Card",
    "netbanking": "Net Banking",
    "cod": "Cash on Delivery",
}

# Sandbox values that always fail.
DECLINED_CARDS: dict[str, str] = {
    "4000000000000002": "Your card was declined by the issuing bank.",
    "4000000000009995": "Payment failed: insufficient funds on card.",
}
DECLINED_UPI_PREFIX = "fail@"


class PaymentDeclined(Exception):
    pass


@dataclass(frozen=True)
class PaymentResult:
    reference: str
    summary: str


def luhn_valid(number: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def card_brand(number: str) -> str:
    if number.startswith(("34", "37")):
        return "Amex"
    if number.startswith("4"):
        return "Visa"
    if number[:2] in {"51", "52", "53", "54", "55"} or 2221 <= int(number[:4]) <= 2720:
        return "Mastercard"
    if number.startswith(("60", "65", "81", "82", "508", "353", "356")):
        return "RuPay"
    return "Card"


def new_reference() -> str:
    return f"pay_{secrets.token_hex(7).upper()}"


def charge(details: Any, amount: Decimal) -> PaymentResult:
    """Charge an online payment method (UPI, card, net banking).

    `details` is one of the validated payment schemas. Raises PaymentDeclined.
    """
    if amount <= 0:
        raise PaymentDeclined("Invalid payment amount.")
    method = details.method
    if method == "upi":
        upi_id = details.upi_id.lower()
        if upi_id.startswith(DECLINED_UPI_PREFIX):
            raise PaymentDeclined("UPI payment request was declined.")
        return PaymentResult(new_reference(), f"UPI \u00b7 {upi_id}")
    if method == "card":
        number = details.card_number
        if number in DECLINED_CARDS:
            raise PaymentDeclined(DECLINED_CARDS[number])
        return PaymentResult(new_reference(), f"{card_brand(number)} \u2022\u2022\u2022\u2022 {number[-4:]}")
    if method == "netbanking":
        return PaymentResult(new_reference(), f"Net Banking \u00b7 {BANKS[details.bank]}")
    raise PaymentDeclined("Unsupported payment method.")

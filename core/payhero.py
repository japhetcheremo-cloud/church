"""PayHero M-Pesa STK Push integration."""
import os
import re
import requests
from django.conf import settings

PAYHERO_BASE_URL = "https://backend.payhero.co.ke/api/v2"


def _headers():
    token = os.getenv("PAYHERO_BASIC_AUTH", "").strip()
    if not token:
        raise ValueError("PAYHERO_BASIC_AUTH is missing from the server .env file.")
    # PayHero supplies a ready-to-use Basic token. Accept either the full
    # 'Basic ...' value or the token portion without the prefix.
    authorization = token if token.lower().startswith("basic ") else f"Basic {token}"
    return {
        "Authorization": authorization,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def normalize_phone(phone):
    digits = re.sub(r"\D", "", str(phone or ""))
    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    elif digits.startswith("7") or digits.startswith("1"):
        digits = "254" + digits
    if not re.fullmatch(r"254(?:7|1)\d{8}", digits):
        raise ValueError("Enter a valid Kenyan M-Pesa number, e.g. 0712345678.")
    return digits


def stk_push(phone, amount, external_reference, customer_name=""):
    channel_id = os.getenv("PAYHERO_CHANNEL_ID", "").strip()
    callback_url = os.getenv("PAYHERO_CALLBACK_URL", "").strip()
    if not channel_id or not channel_id.isdigit():
        raise ValueError("PAYHERO_CHANNEL_ID is missing or invalid in the server .env file.")
    if not callback_url.startswith("https://"):
        raise ValueError("Set PAYHERO_CALLBACK_URL to your public HTTPS callback URL in .env.")

    payload = {
        "amount": int(amount),
        "phone_number": normalize_phone(phone),
        "channel_id": int(channel_id),
        "provider": "m-pesa",
        "external_reference": str(external_reference),
        "callback_url": callback_url,
    }
    if customer_name:
        payload["customer_name"] = customer_name[:100]

    try:
        response = requests.post(
            f"{PAYHERO_BASE_URL}/payments",
            json=payload,
            headers=_headers(),
            timeout=30,
        )
    except requests.RequestException as exc:
        raise ValueError(f"Could not connect to PayHero: {exc}") from exc

    try:
        data = response.json()
    except ValueError:
        data = {"message": response.text[:500]}

    if response.status_code not in (200, 201) or not data.get("success", False):
        detail = data.get("error_message") or data.get("message") or data.get("detail") or str(data)
        raise ValueError(f"PayHero rejected the payment request (HTTP {response.status_code}): {detail}")
    if not data.get("reference") or not data.get("CheckoutRequestID"):
        raise ValueError("PayHero response did not include the expected payment references.")
    return data


def get_transaction_status(reference):
    if not reference:
        raise ValueError("Missing PayHero transaction reference.")
    response = requests.get(
        f"{PAYHERO_BASE_URL}/transaction-status",
        params={"reference": reference},
        headers=_headers(),
        timeout=20,
    )
    response.raise_for_status()
    return response.json()

import base64
import os
from datetime import datetime
import requests
from django.conf import settings

def _config():
    env = os.getenv("MPESA_ENVIRONMENT", "sandbox").lower()
    host = "https://api.safaricom.co.ke" if env == "production" else "https://sandbox.safaricom.co.ke"
    return host

def stk_push(phone, amount, account_reference="CheremoWorship"):
    key = os.getenv("MPESA_CONSUMER_KEY")
    secret = os.getenv("MPESA_CONSUMER_SECRET")
    shortcode = os.getenv("MPESA_SHORTCODE")
    passkey = os.getenv("MPESA_PASSKEY")
    callback = os.getenv("MPESA_CALLBACK_URL")
    if not all([key, secret, shortcode, passkey, callback]):
        raise ValueError("M-Pesa Daraja credentials and public callback URL are not configured in .env.")
    token_response = requests.get(
        _config() + "/oauth/v1/generate?grant_type=client_credentials",
        auth=(key, secret), timeout=20
    )
    token_response.raise_for_status()
    token = token_response.json()["access_token"]
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(f"{shortcode}{passkey}{timestamp}".encode()).decode()
    msisdn = phone.strip().replace("+", "")
    if msisdn.startswith("0"): msisdn = "254" + msisdn[1:]
    if not msisdn.startswith("254"): raise ValueError("Use a Kenyan mobile number, e.g. 0712345678.")
    payload = {
        "BusinessShortCode": shortcode, "Password": password, "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline", "Amount": int(amount),
        "PartyA": msisdn, "PartyB": shortcode, "PhoneNumber": msisdn,
        "CallBackURL": callback, "AccountReference": account_reference[:12],
        "TransactionDesc": "Church giving"
    }
    response = requests.post(_config() + "/mpesa/stkpush/v1/processrequest",
        json=payload, headers={"Authorization": f"Bearer {token}"}, timeout=25)
    response.raise_for_status()
    return response.json()

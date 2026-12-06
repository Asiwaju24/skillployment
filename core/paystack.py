import hashlib
import hmac
from urllib.parse import quote

import requests
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import Enrolment

API = 'https://api.paystack.co'


class PaymentError(Exception):
    pass


class NotFound(PaymentError):
    """Paystack has no payment with this code (the customer never reached the payment page)."""


def _headers():
    return {'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}'}


def initialize(e):
    """Start a Paystack transaction and return the checkout URL. Amount is in kobo."""
    if not settings.PAYSTACK_SECRET_KEY:
        raise PaymentError('Online payment is not set up yet. Please contact the centre.')
    try:
        r = requests.post(f'{API}/transaction/initialize', headers=_headers(), timeout=20, json={
            'email': e.email, 'amount': e.amount_due * 100, 'currency': 'NGN', 'reference': e.reference,
            'callback_url': settings.SITE_URL + reverse('payment_status'),
            # Everything needed to rebuild this enrolment from Paystack's side if our database row is ever missing
            'metadata': {'course': e.course_name, 'course_slug': e.course.slug, 'intake_id': e.intake_id,
                         'mode': e.mode, 'plan': e.plan, 'name': e.name, 'phone': e.phone},
        })
        data = r.json()
    except (requests.RequestException, ValueError):
        raise PaymentError('Payment service is unavailable. Please try again.')
    if not r.ok or not data.get('status'):
        raise PaymentError(data.get('message') or 'Could not start payment.')
    return data['data']['authorization_url']


def fetch(reference):
    """Paystack's own record of a payment. Raises PaymentError (or NotFound) with a plain message."""
    if not settings.PAYSTACK_SECRET_KEY:
        raise PaymentError('PAYSTACK_SECRET_KEY is not set. Check your .env file and restart the server.')
    try:
        r = requests.get(f'{API}/transaction/verify/{quote(reference, safe="")}', headers=_headers(), timeout=20)
        body = r.json()
    except (requests.RequestException, ValueError):
        raise PaymentError('Could not reach Paystack. Check the internet connection and try again.')
    if r.status_code == 404:
        raise NotFound('Paystack has no record of this code.')
    if not r.ok or not body.get('status'):
        raise PaymentError(body.get('message') or 'Paystack could not check this code.')
    return body['data']


def settle(enrolment, tx):
    """Mark paid only if Paystack's data matches what we expect. Safe to call repeatedly."""
    ok = tx.get('status') == 'success' and tx.get('currency') == 'NGN' and tx.get('amount') == enrolment.amount_due * 100
    with transaction.atomic():
        e = Enrolment.objects.select_for_update().get(pk=enrolment.pk)
        if e.status == Enrolment.Status.PAID:
            return
        if ok:
            e.status, e.paid_at = Enrolment.Status.PAID, timezone.now()
            e.save()
        elif tx.get('status') in ('failed', 'abandoned'):
            e.status = Enrolment.Status.FAILED
            e.save()


def recheck(e):
    """Ask Paystack for the real result and update the enrolment. Raises PaymentError on trouble."""
    settle(e, fetch(e.reference))
    e.refresh_from_db()


def refresh(e):
    """Same as recheck but never raises (used by the customer's return page)."""
    try:
        recheck(e)
    except PaymentError:
        e.refresh_from_db()


def valid_signature(body, signature):
    expected = hmac.new(settings.PAYSTACK_SECRET_KEY.encode(), body, hashlib.sha512).hexdigest()
    return bool(settings.PAYSTACK_SECRET_KEY) and hmac.compare_digest(signature, expected)

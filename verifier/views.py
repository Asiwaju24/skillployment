from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core import paystack
from core.models import Enrolment

from .models import Verification
from .services import enrolment_from_paystack, normalise


def superadmin_only(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), reverse('admin:login'))
        if not request.user.is_superuser:   # change to request.user.is_staff to let all staff verify
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def rows():
    return Enrolment.objects.annotate(is_verified=Exists(Verification.objects.filter(enrolment=OuterRef('pk'))))


@superadmin_only
def home(request):
    q = request.GET.get('q', '').strip()
    found = None
    if q:
        code = normalise(q)
        hit = Enrolment.objects.filter(reference__iexact=code).first()
        if hit:
            return redirect('verify_detail', reference=hit.reference)
        found = list(rows().filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) | Q(reference__icontains=q))[:25])
        if not found and ' ' not in q and len(q) >= 6:   # looks like a code we don't have: ask Paystack
            return redirect('verify_detail', reference=code)
    paid = Enrolment.objects.filter(status='paid').count()
    verified = Verification.objects.count()
    return render(request, 'verifier/home.html', {
        'q': q, 'searched': bool(q), 'items': found if q else list(rows()[:20]),
        'stats': {'paid': paid, 'verified': verified, 'waiting': paid - verified,
                  'pending': Enrolment.objects.filter(status='pending').count()}})


@superadmin_only
def detail(request, reference):
    e = Enrolment.objects.select_related('course', 'intake').filter(reference__iexact=reference).first()
    ctx = {'e': e, 'code': reference}
    if e:
        ctx['verification'] = Verification.objects.filter(enrolment=e).select_related('verified_by').first()
    else:
        try:
            tx = paystack.fetch(normalise(reference))
            fields, why = enrolment_from_paystack(tx)
            ctx.update(tx=tx, amount=(tx.get('amount') or 0) // 100, can_recover=bool(fields), why=why)
        except paystack.PaymentError as x:
            ctx['tx_error'] = str(x)
    return render(request, 'verifier/detail.html', ctx)


@superadmin_only
@require_POST
def recheck(request, reference):
    e = get_object_or_404(Enrolment, reference__iexact=reference)
    try:
        paystack.recheck(e)
        messages.success(request, f'Checked with Paystack. Status: {e.get_status_display()}.')
    except paystack.PaymentError as x:
        messages.error(request, str(x))
    return redirect('verify_detail', reference=e.reference)


@superadmin_only
@require_POST
def mark(request, reference):
    e = get_object_or_404(Enrolment, reference__iexact=reference)
    if e.status != Enrolment.Status.PAID:
        messages.error(request, 'Only paid codes can be verified. Re-check with Paystack first.')
    else:
        _, created = Verification.objects.get_or_create(
            enrolment=e, defaults={'verified_by': request.user, 'note': request.POST.get('note', '').strip()[:200]})
        (messages.success if created else messages.info)(request, 'Code verified.' if created else 'This code was already verified.')
    return redirect('verify_detail', reference=e.reference)


@superadmin_only
@require_POST
def recover(request, reference):
    code = normalise(reference)
    existing = Enrolment.objects.filter(reference__iexact=code).first()
    if existing:
        return redirect('verify_detail', reference=existing.reference)
    try:
        tx = paystack.fetch(code)
    except paystack.PaymentError as x:
        messages.error(request, str(x))
        return redirect('verify_detail', reference=code)
    fields, why = enrolment_from_paystack(tx)
    if not fields:
        messages.error(request, why)
        return redirect('verify_detail', reference=code)
    e = Enrolment.objects.create(reference=tx.get('reference') or code, **fields)
    paystack.settle(e, tx)
    messages.success(request, 'Enrolment recovered from Paystack and marked paid.')
    return redirect('verify_detail', reference=e.reference)


@superadmin_only
@require_POST
def sync(request):
    """Ask Paystack about every payment still marked pending (webhooks can't reach a laptop)."""
    pending = list(Enrolment.objects.filter(status='pending').order_by('-created')[:50])
    unknown = 0
    try:
        for e in pending:
            try:
                paystack.recheck(e)
            except paystack.NotFound:
                unknown += 1
    except paystack.PaymentError as x:
        messages.error(request, str(x))
        return redirect('verify_home')
    paid = Enrolment.objects.filter(pk__in=[e.pk for e in pending], status='paid').count()
    messages.success(request, f'Checked {len(pending)} pending: {paid} now paid, {unknown} never reached the payment page.')
    return redirect('verify_home')

import json
from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import paystack
from .forms import ContactForm, EnrolForm, intake_label
from .legal import PRIVACY, TERMS
from .models import FAQ, Category, ContactMessage, Course, Enrolment, Instructor, Intake, NewsPost, Subscriber, Testimonial
from .pricing import price


def published_courses():
    return Course.objects.filter(is_published=True).select_related('category')


def home(request):
    qs = published_courses()
    return render(request, 'home.html', {
        'featured': list(qs.filter(is_featured=True)[:4]) or list(qs[:4]),
        'quotes': [[t.quote, t.author] for t in Testimonial.objects.filter(is_published=True)],
        'news': NewsPost.objects.filter(is_published=True)[:3],
        'next_intake': Intake.upcoming().first(),
    })


def courses(request):
    q = request.GET.get('q', '').strip()
    cat, level, sort = request.GET.get('cat', 'All'), request.GET.get('level', 'All'), request.GET.get('sort', 'pop')
    qs = published_courses()
    if cat not in ('All', ''):
        qs = qs.filter(category__name=cat)
    if level not in ('All', ''):
        qs = qs.filter(level=level)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(summary__icontains=q) | Q(category__name__icontains=q))
    if sort in ('lo', 'hi'):
        qs = qs.order_by('fee' if sort == 'lo' else '-fee')
    return render(request, 'courses.html', {
        'items': qs, 'f': {'q': q, 'cat': cat, 'level': level, 'sort': sort},
        'cats': ['All'] + list(Category.objects.filter(courses__is_published=True).distinct().values_list('name', flat=True)),
        'levels': ['All'] + [v for v, _ in Course.LEVELS],
    })


def course_detail(request, slug):
    c = get_object_or_404(published_courses().select_related('instructor').prefetch_related('modules'), slug=slug)
    related = list(published_courses().exclude(pk=c.pk).filter(category=c.category)[:3])
    if len(related) < 3:
        related += list(published_courses().exclude(pk=c.pk).exclude(pk__in=[r.pk for r in related])[:3 - len(related)])
    return render(request, 'course_detail.html', {
        'c': c, 'related': related, 'next_intake': c.intakes.filter(starts_on__gte=date.today()).exclude(status='full').first()})


def fees(request):
    cs = published_courses()
    return render(request, 'fees.html', {'courses': cs, 'fee_data': {c.slug: c.fee for c in cs}, 'intakes': Intake.upcoming()[:10]})


def about(request):
    return render(request, 'about.html')


def team(request):
    return render(request, 'team.html', {'team': Instructor.objects.filter(is_active=True)})


def news(request):
    return render(request, 'news.html', {'news': NewsPost.objects.filter(is_published=True)})


def news_detail(request, pk):
    post = get_object_or_404(NewsPost, pk=pk, is_published=True)
    return render(request, 'news_detail.html', {'post': post})


def legal(title, sections):
    def view(request):
        return render(request, 'legal.html', {'title': title, 'sections': sections})
    return view


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ContactMessage.objects.create(**form.cleaned_data)
        messages.success(request, 'Message sent. We will reply within one working day.')
        return redirect('contact')
    return render(request, 'contact.html', {'form': form, 'faqs': FAQ.objects.filter(is_published=True)})


def enrol(request):
    form = EnrolForm(request.POST or None, initial={'course': request.GET.get('course', ''), 'mode': 'Physical', 'plan': 'full'})
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        total, due = price(d['course'].fee, d['mode'], d['plan'])  # price comes from the database, never the browser
        e = Enrolment.objects.create(
            name=d['name'], phone=d['phone'], email=d['email'], course=d['course'], course_name=d['course'].name,
            intake=d['intake'], mode=d['mode'], plan=d['plan'], total=total, amount_due=due)
        try:
            return redirect(paystack.initialize(e))
        except paystack.PaymentError as x:
            form.add_error(None, str(x))
    intake_data = {}
    for i in Intake.upcoming():
        intake_data.setdefault(i.course.slug, []).append({'id': i.pk, 'label': f'{intake_label(i).split(": ", 1)[1]} ({i.schedule})'})
    return render(request, 'enrol.html', {
        'form': form, 'fee_data': {c.slug: c.fee for c in Course.objects.filter(is_published=True)}, 'intake_data': intake_data})


def payment_status(request):
    ref = request.GET.get('reference') or request.GET.get('trxref') or ''
    e = Enrolment.objects.filter(reference=ref).select_related('intake').first() if ref else None
    if e and e.status != Enrolment.Status.PAID:
        paystack.refresh(e)
    return render(request, 'payment.html', {'e': e})


@csrf_exempt
@require_POST
def webhook(request):
    """Paystack calls this server-to-server. The signature is checked before anything else."""
    if not paystack.valid_signature(request.body, request.headers.get('x-paystack-signature', '')):
        return HttpResponse(status=401)
    try:
        event = json.loads(request.body)
    except ValueError:
        return HttpResponse(status=400)
    if event.get('event') == 'charge.success':
        tx = event.get('data') or {}
        e = Enrolment.objects.filter(reference=tx.get('reference')).first()
        if e:
            paystack.settle(e, tx)
    return HttpResponse(status=200)


@require_POST
def subscribe(request):
    email = request.POST.get('email', '').strip()
    try:
        validate_email(email)
        Subscriber.objects.get_or_create(email=email.lower())
        messages.success(request, 'You’re subscribed. Thank you.')
    except ValidationError:
        messages.error(request, 'Please enter a valid email address.')
    nxt = request.POST.get('next', '/')
    return redirect(nxt if url_has_allowed_host_and_scheme(nxt, {request.get_host()}) else '/')

from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.forms import modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .superadmin_forms import AdminUserCreateForm, AdminUserUpdateForm, SiteProfileForm
from .models import (
    AdminAuditLog, Category, ContactMessage, Course, CourseModule, Enrolment, FAQ, Instructor,
    Intake, MediaAsset, NewsPost, SiteProfile, Subscriber, Testimonial,
)

User = get_user_model()


def superuser_required(view):
    @wraps(view)
    @login_required(login_url='manage_login')
    def wrapped(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied('The Skillployment management area is restricted to superusers.')
        return view(request, *args, **kwargs)
    return wrapped


class SuperadminLoginView(LoginView):
    template_name = 'manage/login.html'
    authentication_form = AuthenticationForm
    redirect_authenticated_user = False

    def get_success_url(self):
        if self.request.user.is_superuser:
            return reverse('manage_dashboard')
        return reverse('manage_login')

    def form_valid(self, form):
        if not form.get_user().is_superuser:
            form.add_error(None, 'This account does not have superadmin access.')
            return self.form_invalid(form)
        return super().form_valid(form)


def audit(request, action, section, obj='', detail=''):
    AdminAuditLog.objects.create(
        actor=request.user, action=action, section=section,
        object_label=str(obj)[:180], detail=str(detail)[:255],
    )


@superuser_required
def dashboard(request):
    paid = Enrolment.objects.filter(status=Enrolment.Status.PAID)
    context = {
        'course_count': Course.objects.count(),
        'published_courses': Course.objects.filter(is_published=True).count(),
        'instructor_count': Instructor.objects.filter(is_active=True).count(),
        'student_count': Enrolment.objects.values('email').distinct().count(),
        'enrolment_count': Enrolment.objects.count(),
        'pending_count': Enrolment.objects.filter(status=Enrolment.Status.PENDING).count(),
        'paid_count': paid.count(),
        'revenue': paid.aggregate(total=Sum('amount_due'))['total'] or 0,
        'recent_enrolments': Enrolment.objects.select_related('course').order_by('-created')[:8],
        'recent_activity': AdminAuditLog.objects.select_related('actor')[:8],
    }
    return render(request, 'manage/dashboard.html', context)


RESOURCE_CONFIG = {
    'courses': {
        'title': 'Courses', 'model': Course,
        'fields': ('slug', 'name', 'category', 'level', 'duration', 'fee', 'glyph', 'summary', 'instructor', 'is_published', 'is_featured', 'order'),
        'columns': ('name', 'category', 'level', 'fee', 'is_published', 'is_featured'),
        'search': ('name', 'slug', 'summary'),
    },
    'categories': {
        'title': 'Categories', 'model': Category,
        'fields': ('name', 'order'), 'columns': ('name', 'order'), 'search': ('name',),
    },
    'instructors': {
        'title': 'Instructors', 'model': Instructor,
        'fields': ('name', 'role', 'bio', 'color', 'is_active'),
        'columns': ('name', 'role', 'is_active'), 'search': ('name', 'role'),
    },
    'intakes': {
        'title': 'Class intakes', 'model': Intake,
        'fields': ('course', 'starts_on', 'schedule', 'seats', 'status'),
        'columns': ('course', 'starts_on', 'schedule', 'seats', 'status'),
        'search': ('course__name', 'schedule'),
    },
    'modules': {
        'title': 'Course modules', 'model': CourseModule,
        'fields': ('course', 'title', 'order'), 'columns': ('course', 'title', 'order'),
        'search': ('course__name', 'title'),
    },
    'news': {
        'title': 'News and updates', 'model': NewsPost,
        'fields': ('title', 'tag', 'text', 'published_on', 'is_published'),
        'columns': ('title', 'tag', 'published_on', 'is_published'), 'search': ('title', 'tag', 'text'),
    },
    'faqs': {
        'title': 'FAQs', 'model': FAQ,
        'fields': ('question', 'answer', 'order', 'is_published'),
        'columns': ('question', 'order', 'is_published'), 'search': ('question', 'answer'),
    },
    'testimonials': {
        'title': 'Testimonials', 'model': Testimonial,
        'fields': ('quote', 'author', 'is_published', 'order'),
        'columns': ('author', 'quote', 'is_published'), 'search': ('author', 'quote'),
    },
    'media': {
        'title': 'Media library', 'model': MediaAsset,
        'fields': ('name', 'url', 'alt_text', 'notes', 'is_active'),
        'columns': ('name', 'url', 'is_active'), 'search': ('name', 'url', 'notes'),
    },
}


def _resource(slug):
    config = RESOURCE_CONFIG.get(slug)
    if not config:
        raise PermissionDenied('Unknown management section.')
    return config


@superuser_required
def resource_list(request, slug):
    config = _resource(slug)
    qs = config['model'].objects.all()
    q = request.GET.get('q', '').strip()
    if q:
        condition = Q()
        for field in config['search']:
            condition |= Q(**{f'{field}__icontains': q})
        qs = qs.filter(condition)
    items = qs.order_by('-pk')[:150]
    rows = [{'object': obj, 'cells': [('Yes' if getattr(obj, col) is True else 'No' if getattr(obj, col) is False else getattr(obj, col)) for col in config['columns']]} for obj in items]
    return render(request, 'manage/resource_list.html', {
        'slug': slug, 'title': config['title'], 'rows': rows, 'q': q,
        'columns': config['columns'],
    })


@superuser_required
def resource_create(request, slug):
    config = _resource(slug)
    Form = modelform_factory(config['model'], fields=config['fields'])
    form = Form(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        audit(request, AdminAuditLog.Action.CREATE, config['title'], obj, 'Created from superadmin dashboard')
        messages.success(request, f'{config["title"][:-1] if config["title"].endswith("s") else config["title"]} created successfully.')
        return redirect('manage_resource_list', slug=slug)
    return render(request, 'manage/form.html', {'form': form, 'title': f'Add {config["title"]}', 'cancel_url': reverse('manage_resource_list', args=[slug])})


@superuser_required
def resource_edit(request, slug, pk):
    config = _resource(slug)
    obj = get_object_or_404(config['model'], pk=pk)
    Form = modelform_factory(config['model'], fields=config['fields'])
    form = Form(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        audit(request, AdminAuditLog.Action.UPDATE, config['title'], obj, 'Updated from superadmin dashboard')
        messages.success(request, 'Changes saved successfully.')
        return redirect('manage_resource_list', slug=slug)
    return render(request, 'manage/form.html', {'form': form, 'title': f'Edit {obj}', 'cancel_url': reverse('manage_resource_list', args=[slug])})


@superuser_required
def resource_delete(request, slug, pk):
    config = _resource(slug)
    obj = get_object_or_404(config['model'], pk=pk)
    blocked = False
    if config['model'] is Course and obj.enrolments.exists():
        blocked = True
    if config['model'] is Intake and obj.enrolments.exists():
        blocked = True
    if request.method == 'POST':
        if blocked:
            messages.error(request, 'This record is linked to enrolment/payment history. Archive or deactivate it instead of deleting it.')
            return redirect('manage_resource_list', slug=slug)
        label = str(obj)
        try:
            obj.delete()
        except Exception:
            messages.error(request, 'This record is referenced by other records and cannot be deleted safely.')
        else:
            audit(request, AdminAuditLog.Action.DELETE, config['title'], label, 'Deleted from superadmin dashboard')
            messages.success(request, 'Record deleted.')
        return redirect('manage_resource_list', slug=slug)
    return render(request, 'manage/confirm_delete.html', {
        'object': obj, 'title': f'Delete {obj}', 'blocked': blocked,
        'cancel_url': reverse('manage_resource_list', args=[slug]),
    })


@superuser_required
def site_settings(request):
    profile = SiteProfile.get_solo()
    form = SiteProfileForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        profile = form.save()
        audit(request, AdminAuditLog.Action.UPDATE, 'Site settings', profile, 'Updated company profile and homepage hero')
        messages.success(request, 'Company information and homepage settings updated.')
        return redirect('manage_site_settings')
    return render(request, 'manage/site_settings.html', {'form': form})


@superuser_required
def content_hub(request):
    return render(request, 'manage/content_hub.html')


@superuser_required
def enrolments(request):
    qs = Enrolment.objects.select_related('course', 'intake').all()
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    if q:
        qs = qs.filter(Q(reference__icontains=q) | Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q))
    if status in dict(Enrolment.Status.choices):
        qs = qs.filter(status=status)
    return render(request, 'manage/records.html', {'title': 'Enrolments', 'items': qs[:200], 'q': q, 'status': status, 'kind': 'enrolments'})


@superuser_required
@require_GET
def payments(request):
    qs = Enrolment.objects.select_related('course').all()
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    if q:
        qs = qs.filter(Q(reference__icontains=q) | Q(name__icontains=q) | Q(email__icontains=q))
    if status in dict(Enrolment.Status.choices):
        qs = qs.filter(status=status)
    return render(request, 'manage/records.html', {'title': 'Payment records (read-only)', 'items': qs[:200], 'q': q, 'status': status, 'kind': 'payments'})


@superuser_required
def students(request):
    q = request.GET.get('q', '').strip()
    qs = Enrolment.objects.order_by('-created')
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q))
    seen, items = set(), []
    for enrolment in qs[:500]:
        if enrolment.email.lower() in seen:
            continue
        seen.add(enrolment.email.lower())
        items.append({
            'name': enrolment.name, 'email': enrolment.email, 'phone': enrolment.phone,
            'enrolments': Enrolment.objects.filter(email__iexact=enrolment.email).count(),
            'latest': enrolment.created,
        })
    return render(request, 'manage/records.html', {'title': 'Students', 'items': items, 'q': q, 'kind': 'students'})


@superuser_required
def staff_users(request):
    users = User.objects.filter(is_staff=True, is_superuser=False).prefetch_related('groups').order_by('username')
    q = request.GET.get('q', '').strip()
    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    return render(request, 'manage/users.html', {'items': users[:150], 'q': q})


@superuser_required
def staff_create(request):
    form = AdminUserCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        audit(request, AdminAuditLog.Action.CREATE, 'Administrators', user, 'Created staff account')
        messages.success(request, f'Staff account {user.username} created.')
        return redirect('manage_staff')
    return render(request, 'manage/form.html', {'form': form, 'title': 'Add administrator', 'cancel_url': reverse('manage_staff')})


@superuser_required
def staff_edit(request, pk):
    user = get_object_or_404(User, pk=pk, is_staff=True, is_superuser=False)
    form = AdminUserUpdateForm(request.POST or None, instance=user)
    if request.method == 'POST' and form.is_valid():
        updated = form.save()
        audit(request, AdminAuditLog.Action.UPDATE, 'Administrators', updated, 'Updated staff account')
        messages.success(request, 'Administrator account updated.')
        return redirect('manage_staff')
    return render(request, 'manage/form.html', {'form': form, 'title': f'Edit administrator: {user.username}', 'cancel_url': reverse('manage_staff')})


@superuser_required
@require_POST
def staff_toggle(request, pk):
    user = get_object_or_404(User, pk=pk, is_staff=True, is_superuser=False)
    if user.pk == request.user.pk:
        messages.error(request, 'You cannot deactivate your own account here.')
    else:
        user.is_active = not user.is_active
        user.save(update_fields=['is_active'])
        audit(request, AdminAuditLog.Action.UPDATE, 'Administrators', user, 'Activated/deactivated staff account')
        messages.success(request, f'{user.username} is now {"active" if user.is_active else "inactive"}.')
    return redirect('manage_staff')


@superuser_required
def audit_trail(request):
    return render(request, 'manage/audit.html', {'items': AdminAuditLog.objects.select_related('actor')[:200]})


@superuser_required
def inbox(request):
    q = request.GET.get('q', '').strip()
    items = ContactMessage.objects.all()
    if q:
        items = items.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(message__icontains=q))
    return render(request, 'manage/inbox.html', {'items': items[:200], 'q': q, 'title': 'Contact enquiries'})


@superuser_required
def subscribers(request):
    q = request.GET.get('q', '').strip()
    items = Subscriber.objects.all()
    if q:
        items = items.filter(email__icontains=q)
    return render(request, 'manage/subscribers.html', {'items': items[:300], 'q': q, 'title': 'Newsletter subscribers'})

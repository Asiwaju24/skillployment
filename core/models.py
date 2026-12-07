import secrets
from datetime import date

from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Instructor(models.Model):
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=120)
    bio = models.CharField(max_length=250, blank=True)
    color = models.CharField(max_length=7, default='#2641f5', help_text='Avatar colour, e.g. #2641f5')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Course(models.Model):
    LEVELS = [('Beginner', 'Beginner'), ('Intermediate', 'Intermediate'), ('Advanced', 'Advanced')]

    slug = models.SlugField(unique=True, help_text='Used in the web address, e.g. web-development')
    name = models.CharField(max_length=120)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='courses')
    level = models.CharField(max_length=12, choices=LEVELS, default='Beginner')
    duration = models.CharField(max_length=40, help_text='e.g. 3 months')
    fee = models.PositiveIntegerField(help_text='Full fee in naira')
    glyph = models.CharField(max_length=4, blank=True, help_text='Short symbol on the course card')
    summary = models.CharField(max_length=200)
    instructor = models.ForeignKey(Instructor, null=True, blank=True, on_delete=models.SET_NULL, related_name='courses')
    is_published = models.BooleanField(default=True, help_text='Untick to hide from the website without deleting')
    is_featured = models.BooleanField(default=False, help_text='Show on the home page')
    order = models.PositiveSmallIntegerField(default=0)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class CourseModule(models.Model):
    """One topic in a course outline. The place to hang lessons later when you build the LMS."""
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=140)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.course.name}: {self.title}'


class Intake(models.Model):
    """A class that starts on a date. Students enrol into an intake (this becomes the LMS cohort)."""
    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        FEW = 'few', 'Few seats left'
        FULL = 'full', 'Full'

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='intakes')
    starts_on = models.DateField()
    schedule = models.CharField(max_length=80, help_text='e.g. Mon, Wed, Fri, 4pm')
    seats = models.PositiveSmallIntegerField(default=15)
    status = models.CharField(max_length=5, choices=Status.choices, default=Status.OPEN)

    class Meta:
        ordering = ['starts_on']

    @classmethod
    def upcoming(cls):
        return cls.objects.filter(starts_on__gte=date.today(), course__is_published=True).exclude(
            status=cls.Status.FULL).select_related('course')

    def __str__(self):
        return f'{self.course.name} from {self.starts_on}'


class NewsPost(models.Model):
    title = models.CharField(max_length=160)
    tag = models.CharField(max_length=40, help_text='e.g. Announcement, Event')
    text = models.TextField()
    published_on = models.DateField(default=date.today)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['-published_on']

    def __str__(self):
        return self.title


class Testimonial(models.Model):
    quote = models.TextField()
    author = models.CharField(max_length=120, help_text='e.g. Amina B., Web Development graduate')
    is_published = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.author


class FAQ(models.Model):
    question = models.CharField(max_length=200)
    answer = models.TextField()
    order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'FAQ'

    def __str__(self):
        return self.question


class Enrolment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending'
        PAID = 'paid'
        FAILED = 'failed'

    reference = models.CharField(max_length=40, unique=True, editable=False)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    # PROTECT: a course or class with students can't be deleted by accident. Unpublish it instead.
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name='enrolments')
    intake = models.ForeignKey(Intake, null=True, on_delete=models.PROTECT, related_name='enrolments')
    course_name = models.CharField(max_length=120)   # snapshot: stays correct if the course is renamed
    mode = models.CharField(max_length=10)
    plan = models.CharField(max_length=4)             # 'full' or 'half'
    total = models.PositiveIntegerField()              # snapshot of the price agreed, in naira
    amount_due = models.PositiveIntegerField()         # naira charged now
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    paid_at = models.DateTimeField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = 'SK-' + secrets.token_hex(8).upper()
        super().save(*args, **kwargs)

    @property
    def balance(self):
        return self.total - self.amount_due if self.plan == 'half' else 0

    def __str__(self):
        return f'{self.reference} {self.name} ({self.status})'


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']


class Subscriber(models.Model):
    email = models.EmailField(unique=True)
    created = models.DateTimeField(auto_now_add=True)

class SiteProfile(models.Model):
    """Editable public company and homepage settings; a single row is used site-wide."""
    name = models.CharField(max_length=160, default='Skillployment Edtech Consult Ltd')
    short_name = models.CharField(max_length=80, default='Skillployment')
    tagline = models.CharField(max_length=220, blank=True, default='Empowering People · Transforming Learning · Building Futures')
    phone = models.CharField(max_length=40, blank=True, default='+2347066660291')
    email = models.EmailField(blank=True, default='skillployment1@gmail.com')
    address = models.CharField(max_length=255, blank=True, default='Office Room 9, Commissioner Lodge Road, G.R.A., Ilorin, Kwara State, Nigeria')
    whatsapp = models.CharField(max_length=30, blank=True, default='2347066660291')
    linkedin = models.URLField(blank=True, default='https://linkedin.com/in/nuhu-kehinde-muritala-4937166b')
    hero_eyebrow = models.CharField(max_length=120, blank=True, default='SKILLPLOYMENT EDTECH CONSULT LTD')
    hero_title = models.CharField(max_length=240, blank=True, default='Empowering People. Transforming Learning. Building Futures.')
    hero_description = models.TextField(blank=True, default='We connect skills, technology and employment through research-informed training and educational technology solutions designed for people and institutions.')
    hero_proof = models.CharField(max_length=200, blank=True, default='Incorporated in Nigeria · Based in Ilorin, Kwara State')
    hero_image_url = models.URLField(blank=True, help_text='Optional externally hosted image URL. Use durable object storage for production media.')
    hero_image_alt = models.CharField(max_length=180, blank=True, default='Skillployment — learning, digital skills and technology')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'site profile'
        verbose_name_plural = 'site profile'

    def __str__(self):
        return self.name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)


class MediaAsset(models.Model):
    """A managed reference to a durable, externally hosted image or document."""
    name = models.CharField(max_length=120)
    url = models.URLField()
    alt_text = models.CharField(max_length=180, blank=True)
    notes = models.CharField(max_length=240, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class AdminAuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = 'create', 'Created'
        UPDATE = 'update', 'Updated'
        DELETE = 'delete', 'Deleted'
        ACCESS = 'access', 'Access'

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='skillployment_admin_actions')
    action = models.CharField(max_length=10, choices=Action.choices)
    section = models.CharField(max_length=60)
    object_label = models.CharField(max_length=180, blank=True)
    detail = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_action_display()} · {self.section} · {self.object_label}'


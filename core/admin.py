from django.contrib import admin

from .models import (FAQ, Category, ContactMessage, Course, CourseModule, Enrolment, Instructor, Intake, NewsPost,
                     Subscriber, Testimonial)


class ModuleInline(admin.TabularInline):
    model = CourseModule
    extra = 1


class IntakeInline(admin.TabularInline):
    model = Intake
    extra = 0


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'level', 'fee', 'is_published', 'is_featured', 'order')
    list_editable = ('is_published', 'is_featured', 'order')
    list_filter = ('category', 'level', 'is_published')
    search_fields = ('name', 'summary')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ModuleInline, IntakeInline]


@admin.register(Intake)
class IntakeAdmin(admin.ModelAdmin):
    list_display = ('course', 'starts_on', 'schedule', 'seats', 'status')
    list_filter = ('status', 'course')


@admin.register(Enrolment)
class EnrolmentAdmin(admin.ModelAdmin):
    list_display = ('reference', 'name', 'course_name', 'intake', 'plan', 'amount_due', 'status', 'created')
    list_filter = ('status', 'course', 'plan')
    search_fields = ('reference', 'name', 'email', 'phone')
    readonly_fields = tuple(field.name for field in Enrolment._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


for m in (Category, Instructor, NewsPost, Testimonial, FAQ, ContactMessage, Subscriber):
    admin.site.register(m)


from .models import AdminAuditLog, MediaAsset, SiteProfile


@admin.register(SiteProfile)
class SiteProfileAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Company information', {'fields': ('name', 'short_name', 'tagline', 'phone', 'email', 'address', 'whatsapp', 'linkedin')}),
        ('Homepage hero', {'fields': ('hero_eyebrow', 'hero_title', 'hero_description', 'hero_proof', 'hero_image_url', 'hero_image_alt')}),
    )

    def has_add_permission(self, request):
        return not SiteProfile.objects.exists()


@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    list_display = ('name', 'url', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'url', 'notes')


@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor', 'action', 'section', 'object_label')
    list_filter = ('action', 'section')
    search_fields = ('object_label', 'detail', 'actor__username')
    readonly_fields = ('actor', 'action', 'section', 'object_label', 'detail', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

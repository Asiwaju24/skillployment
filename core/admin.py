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
    readonly_fields = ('reference', 'paid_at', 'created')


for m in (Category, Instructor, NewsPost, Testimonial, FAQ, ContactMessage, Subscriber):
    admin.site.register(m)

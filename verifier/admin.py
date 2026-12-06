from django.contrib import admin

from .models import Verification


@admin.register(Verification)
class VerificationAdmin(admin.ModelAdmin):
    list_display = ('enrolment', 'verified_by', 'verified_at', 'note')
    readonly_fields = ('enrolment', 'verified_by', 'verified_at')
    search_fields = ('enrolment__reference', 'enrolment__name')

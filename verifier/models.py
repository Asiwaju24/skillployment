from django.conf import settings
from django.db import models

from core.models import Enrolment


class Verification(models.Model):
    """Record that staff checked a student's payment code (one per enrolment, so a code can't be used twice)."""
    enrolment = models.OneToOneField(Enrolment, on_delete=models.CASCADE, related_name='verification')
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    verified_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-verified_at']

    def __str__(self):
        return f'{self.enrolment.reference} verified by {self.verified_by}'

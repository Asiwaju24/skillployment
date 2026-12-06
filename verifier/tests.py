from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Course, Enrolment, Intake

from .models import Verification

User = get_user_model()
TX = {'status': 'success', 'currency': 'NGN', 'amount': 5400000, 'paid_at': '2026-12-05T10:00:00Z',
      'reference': 'SK-RECOVER0001', 'customer': {'email': 'ada@b.co'},
      'metadata': {'course_slug': 'web', 'mode': 'Online', 'plan': 'half', 'name': 'Ada L', 'phone': '08012345678', 'intake_id': None}}


def reply(data, status=200):
    return MagicMock(ok=status < 400, status_code=status, json=lambda: {'status': status < 400, 'data': data, 'message': 'x'})


@override_settings(PAYSTACK_SECRET_KEY='sk_test_dummy')
class VerifierTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)
        self.boss = User.objects.create_superuser('boss', 'b@x.co', 'pw')
        c = Course.objects.get(slug='web')
        self.e = Enrolment.objects.create(name='Ada L', phone='08012345678', email='ada@b.co', course=c, course_name=c.name,
                                          intake=Intake.objects.get(course=c), mode='Online', plan='half', total=108000, amount_due=54000)
        self.client.force_login(self.boss)

    def test_access_control(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('verify_home')).status_code, 302)
        User.objects.create_user('staff', password='pw', is_staff=True)
        self.client.login(username='staff', password='pw')
        self.assertEqual(self.client.get(reverse('verify_home')).status_code, 403)

    def test_search_by_code_name_and_unknown(self):
        r = self.client.get(reverse('verify_home'), {'q': self.e.reference.lower()})
        self.assertRedirects(r, reverse('verify_detail', args=[self.e.reference]))
        self.assertContains(self.client.get(reverse('verify_home'), {'q': 'Ada'}), self.e.reference)

    def test_cannot_verify_unpaid_then_verify_once(self):
        self.client.post(reverse('verify_mark', args=[self.e.reference]))
        self.assertEqual(Verification.objects.count(), 0)
        Enrolment.objects.filter(pk=self.e.pk).update(status='paid')
        self.client.post(reverse('verify_mark', args=[self.e.reference]), {'note': 'ID seen'})
        self.client.post(reverse('verify_mark', args=[self.e.reference]))
        self.assertEqual(Verification.objects.count(), 1)
        self.assertContains(self.client.get(reverse('verify_detail', args=[self.e.reference])), 'Verified by')

    @patch('core.paystack.requests.get')
    def test_recheck_marks_paid(self, get):
        get.return_value = reply({'status': 'success', 'currency': 'NGN', 'amount': 5400000})
        self.client.post(reverse('verify_recheck', args=[self.e.reference]))
        self.e.refresh_from_db(); self.assertEqual(self.e.status, 'paid')

    @patch('core.paystack.requests.get')
    def test_recover_missing_enrolment(self, get):
        get.return_value = reply(TX)
        self.assertContains(self.client.get(reverse('verify_detail', args=['SK-RECOVER0001'])), 'Recover this enrolment')
        self.client.post(reverse('verify_recover', args=['SK-RECOVER0001']))
        e = Enrolment.objects.get(reference='SK-RECOVER0001')
        self.assertEqual((e.status, e.amount_due, e.email), ('paid', 54000, 'ada@b.co'))

    @patch('core.paystack.requests.get')
    def test_recover_refuses_wrong_amount(self, get):
        get.return_value = reply({**TX, 'amount': 100})
        self.client.post(reverse('verify_recover', args=['SK-RECOVER0001']))
        self.assertFalse(Enrolment.objects.filter(reference='SK-RECOVER0001').exists())

    @patch('core.paystack.requests.get')
    def test_sync_pending(self, get):
        get.return_value = reply({'status': 'success', 'currency': 'NGN', 'amount': 5400000})
        self.client.post(reverse('verify_sync'))
        self.e.refresh_from_db(); self.assertEqual(self.e.status, 'paid')
        get.return_value = reply(None, 404)
        self.assertEqual(self.client.get(reverse('verify_detail', args=['SK-NOPE000001'])).status_code, 200)

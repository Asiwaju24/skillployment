import hashlib
import hmac
import json
from unittest.mock import MagicMock, patch

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, Course, Enrolment, Intake
from .pricing import price

KEY = 'sk_test_dummy'
FORM = {'name': 'Ada Lovelace', 'phone': '08012345678', 'email': 'a@b.co', 'mode': 'Online', 'plan': 'half'}


@override_settings(PAYSTACK_SECRET_KEY=KEY)
class SiteTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def form(self, slug='web'):
        return {**FORM, 'course': slug, 'intake': Intake.objects.get(course__slug=slug).pk}

    def test_pages_render(self):
        for name in ['home', 'courses', 'fees', 'about', 'team', 'news', 'contact', 'enrol', 'privacy', 'terms', 'payment_status']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertContains(self.client.get(reverse('course_detail', args=['web'])), 'Deployment and portfolio')
        self.assertEqual(self.client.get('/courses/nope/').status_code, 404)

    def test_content_comes_from_the_database(self):
        cat = Category.objects.get(name='Data')
        c = Course.objects.create(slug='cloud', name='Cloud Basics', category=cat, duration='5 weeks', fee=65000, summary='Intro to cloud.')
        self.assertContains(self.client.get(reverse('courses')), 'Cloud Basics')
        c.fee = 70000; c.save()
        self.assertContains(self.client.get(reverse('course_detail', args=['cloud'])), '₦70,000')
        c.is_published = False; c.save()
        self.assertNotContains(self.client.get(reverse('courses')), 'Cloud Basics')
        self.assertEqual(self.client.get(reverse('course_detail', args=['cloud'])).status_code, 404)

    def test_filtering_and_search(self):
        r = self.client.get(reverse('courses'), {'cat': 'Design', 'sort': 'lo'})
        self.assertEqual([c.slug for c in r.context['items']], ['graphics', 'uiux'])
        self.assertEqual([c.slug for c in self.client.get(reverse('courses'), {'q': 'python'}).context['items']][:1], ['python'])

    def test_price(self):
        self.assertEqual(price(120000, 'Online', 'half'), (108000, 54000))
        self.assertEqual(price(25000, 'Physical', 'full'), (23750, 23750))

    @patch('core.paystack.requests.post')
    def test_enrol_charges_database_price_and_keeps_snapshot(self, post):
        post.return_value = MagicMock(ok=True, json=lambda: {'status': True, 'data': {'authorization_url': 'https://checkout.paystack.com/abc'}})
        r = self.client.post(reverse('enrol'), self.form())
        self.assertRedirects(r, 'https://checkout.paystack.com/abc', fetch_redirect_response=False)
        e = Enrolment.objects.get()
        self.assertEqual((e.total, e.amount_due, e.course_name), (108000, 54000, 'Web Development'))
        self.assertEqual(post.call_args.kwargs['json']['amount'], 5400000)  # kobo
        Course.objects.filter(slug='web').update(fee=999999, name='Renamed')
        e.refresh_from_db()
        self.assertEqual((e.total, e.course_name), (108000, 'Web Development'))  # later price/name changes don't rewrite history

    def test_intake_must_belong_to_course(self):
        data = {**self.form('web'), 'intake': Intake.objects.get(course__slug='python').pk}
        self.assertContains(self.client.post(reverse('enrol'), data), 'not for the selected course')
        self.assertEqual(Enrolment.objects.count(), 0)

    def test_enrol_validation(self):
        r = self.client.post(reverse('enrol'), {'name': 'A', 'phone': '123', 'email': 'x', 'course': '', 'mode': 'Physical', 'plan': 'full'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Enrolment.objects.count(), 0)

    def test_webhook(self):
        c = Course.objects.get(slug='web')
        e = Enrolment.objects.create(name='A B', phone='0801', email='a@b.co', course=c, course_name=c.name, mode='Physical', plan='full', total=114000, amount_due=114000)

        def send(amount, sig=None):
            body = json.dumps({'event': 'charge.success', 'data': {'reference': e.reference, 'status': 'success', 'currency': 'NGN', 'amount': amount}}).encode()
            sig = sig or hmac.new(KEY.encode(), body, hashlib.sha512).hexdigest()
            return self.client.post(reverse('webhook'), body, content_type='application/json', HTTP_X_PAYSTACK_SIGNATURE=sig)
        send(100); e.refresh_from_db(); self.assertEqual(e.status, 'pending')   # wrong amount
        self.assertEqual(send(11400000, 'bad').status_code, 401)                # bad signature
        send(11400000); e.refresh_from_db(); self.assertEqual(e.status, 'paid')

    def test_subscribe_and_contact(self):
        self.assertContains(self.client.post(reverse('subscribe'), {'email': 'x@y.co', 'next': '/about/'}, follow=True), 'subscribed')
        self.assertContains(self.client.post(reverse('contact'), {'name': 'Ada L', 'email': 'a@b.co', 'message': 'Hello there, a question.'}, follow=True), 'Message sent')

    def test_seed_is_repeatable(self):
        n = (Course.objects.count(), Intake.objects.count())
        call_command('seed_demo', verbosity=0)
        self.assertEqual(n, (Course.objects.count(), Intake.objects.count()))

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import AdminAuditLog, Category, Course, Enrolment, NewsPost, SiteProfile, Testimonial

User = get_user_model()


class SuperadminDashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('owner', 'owner@skillployment.test', 'Strong-Test-Pass-2026!')
        self.staff = User.objects.create_user('operator', 'operator@skillployment.test', 'Strong-Test-Pass-2026!', is_staff=True)
        self.category = Category.objects.create(name='Technology')
        self.course = Course.objects.create(
            slug='web-engineering', name='Web Engineering', category=self.category,
            duration='12 weeks', fee=120000, summary='Practical web engineering programme.',
        )
        self.client.force_login(self.admin)

    def test_dashboard_requires_superuser(self):
        self.assertEqual(self.client.get(reverse('manage_dashboard')).status_code, 200)
        self.client.force_login(self.staff)
        response = self.client.get(reverse('manage_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_sent_to_dashboard_login(self):
        self.client.logout()
        response = self.client.get(reverse('manage_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('manage_login'), response.url)

    def test_staff_account_cannot_authenticate_to_superadmin(self):
        self.client.logout()
        response = self.client.post(reverse('manage_login'), {
            'username': 'operator', 'password': 'Strong-Test-Pass-2026!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'does not have superadmin access')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_course_can_be_created_and_audit_is_written(self):
        response = self.client.post(reverse('manage_resource_create', args=['courses']), {
            'slug': 'data-literacy', 'name': 'Data Literacy', 'category': self.category.pk,
            'level': 'Beginner', 'duration': '6 weeks', 'fee': '50000',
            'glyph': 'DL', 'summary': 'A practical introduction to data literacy.',
            'instructor': '', 'order': '0', 'is_published': 'on',
        })
        self.assertRedirects(response, reverse('manage_resource_list', args=['courses']))
        self.assertTrue(Course.objects.filter(slug='data-literacy').exists())
        self.assertTrue(AdminAuditLog.objects.filter(actor=self.admin, section='Courses', action='create').exists())

    def test_course_with_enrolments_cannot_be_deleted(self):
        Enrolment.objects.create(
            name='Ada Student', phone='08012345678', email='ada@example.test',
            course=self.course, course_name=self.course.name, mode='Online',
            plan='full', total=120000, amount_due=120000,
        )
        response = self.client.post(reverse('manage_resource_delete', args=['courses', self.course.pk]))
        self.assertRedirects(response, reverse('manage_resource_list', args=['courses']))
        self.assertTrue(Course.objects.filter(pk=self.course.pk).exists())
        self.assertTrue(Enrolment.objects.filter(course=self.course).exists())

    def test_payment_records_are_read_only(self):
        response = self.client.get(reverse('manage_payments'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'read-only')
        self.assertEqual(self.client.post(reverse('manage_payments')).status_code, 405)

    def test_company_settings_update_public_context(self):
        response = self.client.post(reverse('manage_site_settings'), {
            'name': 'Skillployment Edtech Consult Ltd',
            'short_name': 'Skillployment',
            'tagline': 'Skills and opportunity',
            'phone': '+2347000000000',
            'email': 'hello@skillployment.test',
            'address': 'Ilorin, Kwara State, Nigeria',
            'whatsapp': '2347000000000',
            'linkedin': 'https://www.linkedin.com/company/skillployment/',
            'hero_eyebrow': 'SKILLPLOYMENT',
            'hero_title': 'Learn. Build. Progress.',
            'hero_description': 'A refreshed homepage introduction for the company.',
            'hero_proof': 'Based in Ilorin, Nigeria',
            'hero_image_url': '',
            'hero_image_alt': 'Skillployment company banner',
        })
        self.assertRedirects(response, reverse('manage_site_settings'))
        self.assertEqual(SiteProfile.objects.get(pk=1).hero_title, 'Learn. Build. Progress.')
        public = self.client.get(reverse('home'))
        self.assertContains(public, 'Learn. Build. Progress.')
        self.assertContains(public, 'hello@skillployment.test')

    def test_staff_account_creation_and_group_assignment(self):
        group = Group.objects.create(name='Content editors')
        response = self.client.post(reverse('manage_staff_create'), {
            'username': 'content-editor',
            'email': 'editor@skillployment.test',
            'first_name': 'Content',
            'last_name': 'Editor',
            'password1': 'Safe-Editor-Pass-2026!',
            'password2': 'Safe-Editor-Pass-2026!',
            'groups': [group.pk],
        })
        self.assertRedirects(response, reverse('manage_staff'))
        created = User.objects.get(username='content-editor')
        self.assertTrue(created.is_staff)
        self.assertFalse(created.is_superuser)
        self.assertQuerySetEqual(created.groups.all(), [group], transform=lambda obj: obj)

    def test_media_reference_can_be_managed(self):
        response = self.client.post(reverse('manage_resource_create', args=['media']), {
            'name': 'Homepage hero',
            'url': 'https://cdn.example.test/skillployment/hero.webp',
            'alt_text': 'Skillployment homepage visual',
            'notes': 'Externally hosted durable image',
            'is_active': 'on',
        })
        self.assertRedirects(response, reverse('manage_resource_list', args=['media']))


class PublicContentPresentationTests(TestCase):
    def test_news_listing_shows_excerpt_and_links_to_full_article(self):
        post = NewsPost.objects.create(
            title='A Skillployment announcement',
            tag='Announcement',
            text='Complete article content. ' * 30,
            is_published=True,
        )
        response = self.client.get(reverse('news'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('news_detail', args=[post.pk]))
        self.assertContains(response, 'Read full update')
        self.assertNotContains(response, 'Complete article content. Complete article content.')

    def test_news_detail_displays_complete_published_article(self):
        post = NewsPost.objects.create(
            title='A Skillployment announcement',
            tag='Announcement',
            text='This is the complete article body with all the important information.',
            is_published=True,
        )
        response = self.client.get(reverse('news_detail', args=[post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, post.title)
        self.assertContains(response, post.text)

    def test_unpublished_news_detail_returns_404(self):
        post = NewsPost.objects.create(
            title='Draft update', tag='Draft', text='Not public.', is_published=False,
        )
        self.assertEqual(self.client.get(reverse('news_detail', args=[post.pk])).status_code, 404)

    def test_homepage_includes_career_guidance_and_testimonials(self):
        Testimonial.objects.create(
            quote='The training helped me plan my next steps.',
            author='A Skillployment learner',
            is_published=True,
        )
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Career Guidance')
        self.assertContains(response, 'Stories from our learning community.')
        self.assertContains(response, 'The training helped me plan my next steps.')

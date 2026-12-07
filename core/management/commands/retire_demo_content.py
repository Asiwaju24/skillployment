from django.core.management.base import BaseCommand
from django.db.models import Q

from core.models import Course, FAQ, Instructor, NewsPost, Testimonial


class Command(BaseCommand):
    help = (
        "Hide the exact fictional records from the original demo seed. "
        "No courses, enrolments, payments or customer records are deleted."
    )

    def handle(self, *args, **options):
        demo_slugs = [
            "web", "python", "data", "uiux", "graphics", "marketing",
            "cyber", "found",
        ]
        demo_people = [
            "Adaeze Okafor", "Ibrahim Salami", "Zainab Yusuf", "Tunde Balogun",
        ]
        demo_news = [
            "January 2027 intake now open",
            "Five ways to start learning to code",
            "Open day at the Ilorin centre",
            "Graduate story: from a market stall to web developer",
        ]
        demo_testimonials = [
            "Amina B., Web Development graduate",
            "David O., Computer Foundations",
            "Funke A., Digital Marketing",
        ]
        demo_faqs = [
            "Do I need my own laptop?",
            "Can I pay in instalments?",
            "Do I get a certificate?",
            "Can school students join?",
        ]

        courses = Course.objects.filter(slug__in=demo_slugs, is_published=True)
        course_count = courses.update(is_published=False)
        instructor_count = Instructor.objects.filter(
            name__in=demo_people, is_active=True
        ).update(is_active=False)
        news_count = NewsPost.objects.filter(
            title__in=demo_news, is_published=True
        ).update(is_published=False)
        testimonial_count = Testimonial.objects.filter(
            author__in=demo_testimonials, is_published=True
        ).update(is_published=False)
        faq_count = FAQ.objects.filter(
            question__in=demo_faqs, is_published=True
        ).update(is_published=False)

        self.stdout.write(self.style.SUCCESS(
            "Demo content hidden (not deleted): "
            f"{course_count} courses, {instructor_count} instructors, "
            f"{news_count} news posts, {testimonial_count} testimonials, "
            f"{faq_count} FAQs."
        ))

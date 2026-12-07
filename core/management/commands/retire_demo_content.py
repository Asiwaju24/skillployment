from django.core.management.base import BaseCommand
from django.db.models import Q

from core.models import Course, FAQ, Instructor, NewsPost, Testimonial


class Command(BaseCommand):
    help = (
        "Hide only the exact fictional records from the original demo seed. "
        "No courses, enrolments, payments or customer records are deleted."
    )

    def handle(self, *args, **options):
        # Match both the original slug and original title. If a demo course
        # has since been converted into a real programme, leave it published.
        demo_courses = {
            "web": "Web Development",
            "python": "Python Programming",
            "data": "Data Analysis",
            "uiux": "UI/UX Design",
            "graphics": "Graphic Design",
            "marketing": "Digital Marketing",
            "cyber": "Cybersecurity Basics",
            "found": "Computer Foundations",
        }
        course_match = Q()
        for slug, title in demo_courses.items():
            course_match |= Q(slug=slug, name=title)
        course_count = Course.objects.filter(
            course_match, is_published=True
        ).update(is_published=False)

        demo_people = [
            "Adaeze Okafor", "Ibrahim Salami", "Zainab Yusuf", "Tunde Balogun",
        ]
        instructor_count = Instructor.objects.filter(
            name__in=demo_people, is_active=True
        ).update(is_active=False)

        demo_news = [
            "January 2027 intake now open",
            "Five ways to start learning to code",
            "Open day at the Ilorin centre",
            "Graduate story: from a market stall to web developer",
        ]
        news_count = NewsPost.objects.filter(
            title__in=demo_news, is_published=True
        ).update(is_published=False)

        demo_testimonials = [
            "Amina B., Web Development graduate",
            "David O., Computer Foundations",
            "Funke A., Digital Marketing",
        ]
        testimonial_count = Testimonial.objects.filter(
            author__in=demo_testimonials, is_published=True
        ).update(is_published=False)

        demo_faqs = [
            "Do I need my own laptop?",
            "Can I pay in instalments?",
            "Do I get a certificate?",
            "Can school students join?",
        ]
        faq_count = FAQ.objects.filter(
            question__in=demo_faqs, is_published=True
        ).update(is_published=False)

        self.stdout.write(self.style.SUCCESS(
            "Demo content hidden (not deleted): "
            f"{course_count} courses, {instructor_count} instructors, "
            f"{news_count} news posts, {testimonial_count} testimonials, "
            f"{faq_count} FAQs."
        ))

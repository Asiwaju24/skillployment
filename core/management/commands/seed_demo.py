from datetime import date

from django.core.management.base import BaseCommand

from core.models import FAQ, Category, Course, CourseModule, Instructor, Intake, NewsPost, Testimonial

INSTRUCTORS = [
    ('Adaeze Okafor', 'Lead, Web Development', '10 years building products for fintech and education startups.', '#2641f5'),
    ('Ibrahim Salami', 'Data and Python Instructor', 'Data analyst who loves turning spreadsheets into stories.', '#0f7a4a'),
    ('Zainab Yusuf', 'UI/UX Design Instructor', 'Product designer who has shipped apps used by thousands.', '#a34a00'),
    ('Tunde Balogun', 'Marketing and Security', 'Runs digital campaigns for local brands and teaches online safety.', '#6b2fb3'),
]
# slug, name, category, level, duration, fee, glyph, summary, instructor index, featured, modules
COURSES = [
    ('web', 'Web Development', 'Software', 'Beginner', '4 months', 120000, '</>', 'Build responsive websites and web apps from scratch, then put them online.', 0, True, ['HTML and CSS foundations', 'JavaScript essentials', 'Building real projects', 'Deployment and portfolio']),
    ('python', 'Python Programming', 'Software', 'Beginner', '3 months', 90000, 'Py', 'Learn the friendliest first programming language and use it to solve real problems.', 1, True, ['Python basics', 'Functions and data', 'Automation scripts', 'Intro to Django']),
    ('data', 'Data Analysis', 'Data', 'Intermediate', '3 months', 100000, 'Σ', 'Turn raw numbers into charts and decisions with Excel, SQL and Python.', 2, True, ['Excel for analysis', 'SQL queries', 'Python and charts', 'Dashboards and reporting']),
    ('uiux', 'UI/UX Design', 'Design', 'Beginner', '2 months', 80000, '◧', 'Design apps people enjoy using, from first sketch to clickable prototype.', 3, True, ['Design principles', 'Wireframes in Figma', 'Prototyping', 'Usability testing']),
    ('graphics', 'Graphic Design', 'Design', 'Beginner', '2 months', 60000, '✎', 'Create logos, posters and social media graphics that look professional.', 3, False, ['Colour and layout', 'Typography', 'Canva and Photoshop', 'Brand kit project']),
    ('marketing', 'Digital Marketing', 'Marketing', 'Beginner', '6 weeks', 55000, '↗', 'Grow a business online with social media, ads, email and simple analytics.', 2, False, ['Social media strategy', 'Content planning', 'Paid ads basics', 'Analytics and reports']),
    ('cyber', 'Cybersecurity Basics', 'Software', 'Beginner', '6 weeks', 70000, '⛨', 'Understand common online threats and how to protect people and businesses.', 1, False, ['Threats and risks', 'Safe devices and passwords', 'Phishing awareness', 'Basic network security']),
    ('found', 'Computer Foundations', 'Foundations', 'Beginner', '2 weeks', 25000, '⌨', 'Typing, files, internet and online safety. The perfect first step into tech.', 0, False, ['Computer basics', 'Word and Excel', 'Internet and email', 'Staying safe online']),
]
INTAKES = [('found', date(2027, 1, 5), 'Mon to Fri, 9am', 'open'), ('web', date(2027, 1, 11), 'Mon, Wed, Fri, 4pm', 'open'),
           ('python', date(2027, 1, 12), 'Tue, Thu, 4pm', 'open'), ('data', date(2027, 1, 16), 'Saturdays, 10am', 'few'),
           ('marketing', date(2027, 1, 18), 'Tue, Thu, 5pm', 'open'), ('uiux', date(2027, 1, 19), 'Mon, Wed, 5pm', 'open'),
           ('graphics', date(2027, 1, 23), 'Saturdays, 1pm', 'open'), ('cyber', date(2027, 1, 25), 'Tue, Thu, 5pm', 'open')]
NEWS = [('January 2027 intake now open', 'Announcement', date(2026, 11, 28), 'Registration is open for our January classes in web development, data and design. Classes are limited to 15 students.'),
        ('Five ways to start learning to code', 'Learning tips', date(2026, 11, 20), 'Pick one language, practise daily, build small projects and ask questions early. Consistency beats speed.'),
        ('Open day at the Ilorin centre', 'Event', date(2026, 11, 12), 'Visit the training lab, meet instructors and try a free 30-minute taster class on Saturday mornings.'),
        ('Graduate story: from a market stall to web developer', 'Student story', date(2026, 11, 2), 'How one graduate built an online shop for her family business after four months of training.')]
QUOTES = [('I joined with no coding knowledge. Four months later I built a school portal for my cousin’s school and got paid for it.', 'Amina B., Web Development graduate'),
          ('The instructors explain things slowly and let you ask anything. I never felt left behind.', 'David O., Computer Foundations'),
          ('The marketing course gave me real campaigns to run. I now manage social media for three local shops.', 'Funke A., Digital Marketing')]
FAQS = [('Do I need my own laptop?', 'No. The centre has computers for class hours, but your own laptop helps you practise at home.'),
        ('Can I pay in instalments?', 'Yes. Pay half when you register and half at the midpoint of the course.'),
        ('Do I get a certificate?', 'Yes, after you finish your final project and attend at least 80% of classes.'),
        ('Can school students join?', 'Yes. Weekend classes suit students. Under-18s need a parent or guardian to sign.')]


class Command(BaseCommand):
    help = 'Load the demo content (safe to run again: it updates by slug/name and never deletes).'

    def handle(self, *args, **opts):
        people = [Instructor.objects.update_or_create(name=n, defaults=dict(role=r, bio=b, color=c))[0] for n, r, b, c in INSTRUCTORS]
        for i, (slug, name, cat, lvl, dur, fee, glyph, summary, inst, feat, mods) in enumerate(COURSES):
            category, _ = Category.objects.get_or_create(name=cat, defaults={'order': i})
            course, _ = Course.objects.update_or_create(slug=slug, defaults=dict(
                name=name, category=category, level=lvl, duration=dur, fee=fee, glyph=glyph, summary=summary,
                instructor=people[inst], is_featured=feat, order=i))
            if not course.modules.exists():
                CourseModule.objects.bulk_create([CourseModule(course=course, title=t, order=n) for n, t in enumerate(mods)])
        for slug, day, sched, status in INTAKES:
            Intake.objects.get_or_create(course=Course.objects.get(slug=slug), starts_on=day, defaults=dict(schedule=sched, status=status))
        for t, tag, day, text in NEWS:
            NewsPost.objects.get_or_create(title=t, defaults=dict(tag=tag, published_on=day, text=text))
        for n, (q, a) in enumerate(QUOTES):
            Testimonial.objects.get_or_create(author=a, defaults=dict(quote=q, order=n))
        for n, (q, a) in enumerate(FAQS):
            FAQ.objects.get_or_create(question=q, defaults=dict(answer=a, order=n))
        if opts['verbosity']:
            self.stdout.write(self.style.SUCCESS('Demo content loaded.'))

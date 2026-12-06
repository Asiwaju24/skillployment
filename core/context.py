from django.conf import settings

NAV = [('home', 'Home'), ('courses', 'Courses'), ('fees', 'Fees'), ('about', 'About'),
       ('team', 'Instructors'), ('news', 'News'), ('contact', 'Contact')]


def site(request):
    name = request.resolver_match.url_name if request.resolver_match else ''
    return {'SITE': settings.SITE, 'NAV': NAV, 'ACTIVE': 'courses' if name == 'course_detail' else name}

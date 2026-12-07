from django.conf import settings

NAV = [
    ('home', 'Home'),
    ('about', 'About'),
    ('team', 'Leadership'),
    ('courses', 'Training'),
    ('fees', 'Programme enquiries'),
    ('news', 'Updates'),
    ('contact', 'Contact'),
]


def site(request):
    name = request.resolver_match.url_name if request.resolver_match else ''
    return {
        'SITE': settings.SITE,
        'NAV': NAV,
        'ACTIVE': 'courses' if name == 'course_detail' else name,
    }

from django.conf import settings

from .models import SiteProfile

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
    site_data = dict(settings.SITE)
    profile = SiteProfile.objects.filter(pk=1).first()
    if profile:
        site_data.update({
            'name': profile.name, 'short': profile.short_name, 'tagline': profile.tagline,
            'phone': profile.phone, 'email': profile.email, 'address': profile.address,
            'whatsapp': profile.whatsapp, 'linkedin': profile.linkedin,
            'hero_eyebrow': profile.hero_eyebrow, 'hero_title': profile.hero_title,
            'hero_description': profile.hero_description, 'hero_proof': profile.hero_proof,
            'hero_image_url': profile.hero_image_url, 'hero_image_alt': profile.hero_image_alt,
        })
    return {
        'SITE': site_data,
        'NAV': NAV,
        'ACTIVE': 'courses' if name == 'course_detail' else name,
    }

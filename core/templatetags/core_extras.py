from django import template

register = template.Library()


@register.filter
def naira(value):
    return f'₦{int(value):,}'


@register.filter
def initials(name):
    return ''.join(w[0] for w in str(name).split()[:2])

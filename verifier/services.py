import json

from core.models import Course, Intake
from core.pricing import price


def normalise(code):
    """Our codes look like SK-ABC123... Staff may type them in lower case or with spaces."""
    code = code.strip()
    return code.upper() if code.lower().startswith('sk-') else code


def enrolment_from_paystack(tx):
    """Rebuild an enrolment from Paystack's record when our database has no row for the code.

    Returns (fields, None) when it is safe to recreate it, else (None, reason)."""
    if tx.get('status') != 'success':
        return None, f"Paystack says this payment is '{tx.get('status')}', not successful."
    meta = tx.get('metadata') or {}
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except ValueError:
            meta = {}
    course = Course.objects.filter(slug=meta.get('course_slug')).first()
    if not (course and meta.get('name') and meta.get('phone') and meta.get('mode') in ('Physical', 'Online') and meta.get('plan') in ('full', 'half')):
        return None, ('Paystack confirms the payment but does not hold the course details for it '
                      '(it was made before this feature existed). Add the enrolment by hand in the admin.')
    intake = Intake.objects.filter(pk=meta.get('intake_id'), course=course).first() if meta.get('intake_id') else None
    total, due = price(course.fee, meta['mode'], meta['plan'])
    if tx.get('currency') != 'NGN' or tx.get('amount') != due * 100:
        return None, 'The amount Paystack received does not match the current course price. Check it by hand before recovering.'
    email = (tx.get('customer') or {}).get('email', '')
    return dict(name=meta['name'], phone=meta['phone'], email=email, course=course, course_name=course.name,
                intake=intake, mode=meta['mode'], plan=meta['plan'], total=total, amount_due=due), None

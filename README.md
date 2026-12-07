# Skillployment (Django templates + Paystack)

Server-rendered Django site. No separate API, no CORS: Django serves the pages and talks to Paystack.

## Run it
```
python -m venv venv
venv\Scripts\activate                 # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo            # loads the demo courses, instructors, classes, news, FAQs
python manage.py createsuperuser      # to see enrolments at /admin/
set PAYSTACK_SECRET_KEY=sk_test_xxxx  # macOS/Linux: export PAYSTACK_SECRET_KEY=sk_test_xxxx
python manage.py runserver
```
Open http://127.0.0.1:8000

## Where things are
- `core/models.py`    Course, CourseModule, Intake (class dates), Instructor, Category, NewsPost, Testimonial, FAQ, Enrolment.
- `core/pricing.py`   the discount rules. The fee itself comes from the Course row in the database.
- `core/management/commands/seed_demo.py`  demo content (safe to re-run, never deletes).
- `core/views.py`     one view per page, plus enrol, payment_status, webhook, subscribe.
- `core/paystack.py`  initialize, verify, signature check.
- `templates/`        base.html + one template per page.
- `static/`           css/style.css and js/main.js (theme, menu, price preview).

## Verifying payment codes (staff)
After paying, a student sees a code like `SK-3F9A...`. Sign in at `/admin/` as a superuser, then open **`/staff/verify/`**:
- Type a code (or a name, phone or email) to see who paid, for what course and class, and how much.
- **Mark code as verified** records who checked it and when, so one code can't be used twice.
- **Re-check with Paystack** asks Paystack for the real result (use it if a payment still shows pending).
- **Sync pending payments** re-checks every pending payment at once. Do this on your laptop, because Paystack's webhook can't reach `127.0.0.1`.
- If a code is missing from the database, the page looks it up on Paystack and can **Recover** the enrolment (for payments made after this feature was added).
To let all staff (not just superusers) verify, change `is_superuser` to `is_staff` in `verifier/views.py`.

## Managing content (Django admin, /admin/)
Nothing about courses is hard-coded in the pages. Add, edit or hide it in the admin:
- **Courses**: fee, level, summary, modules (outline) and class dates are edited on one page.
  Untick *Is published* to hide a course. Don't delete a course that has students: it is protected on purpose.
- **Intakes** are the classes that start on a date. The enrolment form only offers upcoming, non-full intakes.
  The demo dates are in January 2027, so add new intakes when they pass.
- **Enrolments** keep a snapshot of the course name and price at the time of payment, so later edits don't change history.

## Growing into an LMS
`Intake` is your cohort and `CourseModule` is where lessons will hang. The next steps are a
`Student` (link to Django's User) on `Enrolment`, a `Lesson` model under `CourseModule`, and a
student dashboard that only shows courses with a paid enrolment.

## Paystack
1. Use TEST keys (Paystack Dashboard > Settings > API Keys & Webhooks). No real money moves.
2. Pay with Paystack's test card (see their docs for the current test cards).
3. After paying, Paystack sends the customer to `/payment/?reference=...` and the site verifies it.
4. Webhook (recommended): set the test webhook URL to `https://<public-url>/paystack/webhook/`
   (use ngrok while developing; also set SITE_URL to that address).

## Before going live
- Live keys need Paystack business verification. Use HTTPS.
- In settings.py: new SECRET_KEY from an environment variable, DEBUG=False, ALLOWED_HOSTS, and `SITE_URL` set to your real domain.
- Run `python manage.py collectstatic` and serve static files (e.g. WhiteNoise).
- Never commit the Paystack secret key.
- The second instalment is recorded (balance shown to the student) but not collected automatically.

Run the tests: `python manage.py test`

## Company website content update

The public pages now use the supplied Skillployment Edtech Consult Ltd profile:
- Company background, incorporation details, service pillars and audiences.
- Founder profile and selected professional achievements.
- Company email, telephone, office address and LinkedIn profile.
- SVG logo and favicon assets in `static/images/`.

The original sample catalogue data (sample courses, instructors, intake dates, testimonials, FAQs and news posts) is not presented as confirmed company information. If the database was previously populated with the original demo command, run this **once** after deployment to unpublish those exact demo records without deleting enrolments or payment history:

```bash
python manage.py retire_demo_content
```

After that, add only confirmed programme details, dates, fees and instructors through Django Admin. Do not run `seed_demo` against production; it is retained for automated tests and local development.

## Superadmin dashboard

A separate Skillployment-branded administration area is available at `/manage/`.

1. Deploy the code and run database migrations with `python manage.py migrate` before serving requests.
2. Sign in at `/manage/login/` using an existing Django superuser account. No new superuser is created automatically.
3. Use **Courses**, **Categories**, **Course modules**, **Instructors** and **Class intakes** to maintain the training catalogue.
4. Use **Students**, **Enrolments** and **Payments** to review records. Payment and enrolment status are read-only in this dashboard; Paystack webhooks and the existing verification/recheck tools remain responsible for settlement.
5. Use **Company & site settings** to edit company contact details and homepage hero copy. News, FAQs and testimonials are managed from the content centre.
6. Use **Administrators** to create staff accounts, assign existing Django permission groups and deactivate access. Only superusers can enter `/manage/`; create/configure groups under Django Admin.
7. Review **Activity log** for changes performed through this dashboard.

### Media on Render

The dashboard's media library stores URLs to durable externally hosted assets. It does not upload files to the Render web-service filesystem because that filesystem is ephemeral. Keep the current repository-managed logo and `hero.png` as static assets, or host future uploads in persistent object storage and paste their HTTPS URL into the company settings/media library.

### Database and payment safety

The dashboard adds the `SiteProfile`, `MediaAsset` and `AdminAuditLog` tables. Existing enrolment and payment records are not rewritten. Courses and intakes linked to enrolment history cannot be deleted; unpublish or deactivate them instead. Enrolment/payment records are read-only in Django Admin as well as the custom dashboard.


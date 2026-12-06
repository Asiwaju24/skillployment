import re

from django import forms

from .models import Course, Intake


class EnrolForm(forms.Form):
    name = forms.CharField(label='Full name', min_length=3, max_length=120)
    phone = forms.CharField(label='Phone number', widget=forms.TextInput(attrs={'placeholder': '08012345678', 'type': 'tel'}))
    email = forms.EmailField(label='Email address')
    course = forms.ModelChoiceField(label='Course', queryset=Course.objects.none(), to_field_name='slug', empty_label='Select a course')
    intake = forms.ModelChoiceField(label='Start date', queryset=Intake.objects.none(), empty_label='Select a start date')
    mode = forms.ChoiceField(label='Class type', choices=[('Physical', 'Physical class'), ('Online', 'Online class (10% off)')])
    plan = forms.ChoiceField(label='Payment plan', choices=[('full', 'Pay in full (5% off)'), ('half', 'Two instalments (pay half now)')])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['course'].queryset = Course.objects.filter(is_published=True)
        self.fields['intake'].queryset = Intake.upcoming()
        self.fields['intake'].label_from_instance = intake_label

    def clean_phone(self):
        p = self.cleaned_data['phone'].replace(' ', '')
        if not re.fullmatch(r'(\+234|0)\d{10}', p):
            raise forms.ValidationError('Enter a valid Nigerian phone number, e.g. 08012345678.')
        return p

    def clean(self):
        d = super().clean()
        if d.get('course') and d.get('intake') and d['intake'].course_id != d['course'].id:
            self.add_error('intake', 'This start date is not for the selected course.')
        return d


def intake_label(i):
    return f'{i.course.name}: {i.starts_on.day} {i.starts_on:%b %Y}'


class ContactForm(forms.Form):
    name = forms.CharField(label='Full name', min_length=3, max_length=120)
    email = forms.EmailField(label='Email')
    message = forms.CharField(label='Message', min_length=10, widget=forms.Textarea(attrs={'rows': 4}))

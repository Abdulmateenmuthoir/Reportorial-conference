from django import forms
from django.conf import settings

from .models import AreaCouncil, EventSession, Institution, Registration

INPUT = (
    'w-full rounded-xl border border-ink-200 bg-white px-4 py-3 text-[15px] '
    'text-ink-900 placeholder:text-ink-400 transition '
    'focus:border-accent-9 focus:outline-none focus:ring-2 focus:ring-accent-9/20'
)

FILE_INPUT = (
    'w-full rounded-xl border border-dashed border-ink-300 bg-accent-1 px-4 py-3 '
    'text-[14px] text-ink-700 file:mr-4 file:rounded-lg file:border-0 '
    'file:bg-accent-12 file:px-4 file:py-2 file:text-[13px] file:font-semibold '
    'file:text-white hover:file:bg-accent-11'
)

# A phone photograph of a receipt is routinely 4-6 MB, so the cap has to sit
# above that; much higher and one upload can exhaust the host's request limit.
MAX_RECEIPT_MB = 8


class RegistrationForm(forms.ModelForm):
    class Meta:
        model = Registration
        fields = [
            'full_name',
            'email',
            'phone',
            'gender',
            'institution',
            'institution_other',
            'area_council',
            'area_council_other',
            'department',
            'level',
            'session',
            'medical_notes',
            'receipt',
            'payment_reference',
        ]
        widgets = {
            'full_name': forms.TextInput(
                attrs={'class': INPUT, 'placeholder': 'Enter your full name'}
            ),
            'email': forms.EmailInput(
                attrs={'class': INPUT, 'placeholder': 'you@example.com'}
            ),
            'phone': forms.TextInput(
                attrs={'class': INPUT, 'placeholder': '+234 800 000 0000'}
            ),
            'gender': forms.Select(attrs={'class': INPUT}),
            'institution': forms.Select(attrs={'class': INPUT, 'id': 'id_institution'}),
            'institution_other': forms.TextInput(attrs={
                'class': INPUT,
                'placeholder': 'Type the name of your institution',
            }),
            'area_council': forms.Select(attrs={'class': INPUT, 'id': 'id_area_council'}),
            'area_council_other': forms.TextInput(attrs={
                'class': INPUT,
                'placeholder': 'Type the name of your Area Council',
            }),
            'department': forms.TextInput(
                attrs={'class': INPUT, 'placeholder': 'e.g. Computer Science'}
            ),
            'level': forms.TextInput(
                attrs={'class': INPUT, 'placeholder': 'e.g. 300 Level / ND II'}
            ),
            'session': forms.Select(attrs={'class': INPUT}),
            'medical_notes': forms.TextInput(attrs={
                'class': INPUT,
                'placeholder': 'Allergies, medication or dietary needs (optional)',
            }),
            'receipt': forms.ClearableFileInput(attrs={
                'class': FILE_INPUT,
                'accept': 'image/*',
            }),
            'payment_reference': forms.TextInput(attrs={
                'class': INPUT,
                'placeholder': 'Transaction reference (optional)',
            }),
        }
        labels = {
            'full_name': 'Full name',
            'email': 'Email address',
            'phone': 'Phone number',
            'gender': 'Are you a brother or a sister?',
            'institution': 'Higher institution',
            'institution_other': 'If other, please specify',
            'area_council': 'Area Council',
            'area_council_other': 'If other, please specify',
            'department': 'Department / Course',
            'level': 'Level',
            'session': 'Registering for',
            'medical_notes': 'Medical or dietary needs',
            'receipt': 'Upload your payment receipt',
            'payment_reference': 'Transaction reference',
        }
        help_texts = {
            'gender': 'Accommodation at the camp is arranged separately for '
                      'brothers and sisters.',
            'receipt': 'A screenshot or clear photograph of the transfer. '
                       'Your registration is verified against this.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['institution'].queryset = Institution.objects.filter(is_active=True)
        self.fields['institution'].empty_label = 'Select your institution'
        self.fields['area_council'].queryset = AreaCouncil.objects.filter(is_active=True)
        self.fields['area_council'].empty_label = 'Select your Area Council'

        open_sessions = EventSession.objects.filter(is_open=True)
        self.fields['session'].queryset = open_sessions
        self.fields['session'].empty_label = None
        # COHIC normally runs as a single camp. With one session there is
        # nothing to choose, so the template hides the field and this supplies
        # the answer.
        self.only_session = open_sessions.first() if open_sessions.count() == 1 else None
        if self.only_session:
            self.fields['session'].initial = self.only_session
            self.fields['session'].required = False

        # A plain choice field has no `empty_label`; its blank option is
        # Django's "---------", which reads as a glitch on a public form.
        self.fields['gender'].choices = [
            ('', 'Select one'), *Registration.GENDER_CHOICES,
        ]

        for name in ('institution_other', 'area_council_other', 'department',
                     'level', 'medical_notes', 'payment_reference'):
            self.fields[name].required = False

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_receipt(self):
        receipt = self.cleaned_data.get('receipt')
        if receipt and receipt.size > MAX_RECEIPT_MB * 1024 * 1024:
            raise forms.ValidationError(
                f'That file is {receipt.size / 1024 / 1024:.1f} MB. Please upload '
                f'an image under {MAX_RECEIPT_MB} MB; a screenshot is usually '
                f'much smaller than a photograph.'
            )
        return receipt

    def clean_session(self):
        session = self.cleaned_data.get('session')
        return session or self.only_session

    def clean(self):
        cleaned = super().clean()

        # "Other" is only useful if we learn what the other one is.
        institution = cleaned.get('institution')
        if institution and institution.is_other and not cleaned.get('institution_other'):
            self.add_error(
                'institution_other',
                'Please type the name of your institution.',
            )

        council = cleaned.get('area_council')
        if council and council.is_other and not cleaned.get('area_council_other'):
            self.add_error(
                'area_council_other',
                'Please type the name of your Area Council.',
            )

        session = cleaned.get('session')
        email = cleaned.get('email')

        if session:
            if not session.is_open:
                raise forms.ValidationError(
                    'Registration for the convention is currently closed.'
                )
            if session.is_full:
                raise forms.ValidationError(
                    f'{session.name} has reached its capacity of {session.capacity} '
                    f'delegates. Please contact us to join the waiting list.'
                )
            if email and Registration.objects.filter(
                email=email, session=session
            ).exists():
                raise forms.ValidationError(
                    'This email address is already registered for the convention. '
                    'Check your inbox for your ticket, or contact us if you '
                    'believe this is a mistake.'
                )
        return cleaned

    def save(self, commit=True):
        registration = super().save(commit=False)
        # The fee is fixed, so record what we expect rather than asking the
        # delegate to type an amount they could get wrong.
        registration.amount_paid = settings.PAYMENT['amount']
        if commit:
            registration.save()
        return registration


class SubscriberForm(forms.Form):
    full_name = forms.CharField(
        max_length=160,
        required=False,
        widget=forms.TextInput(
            attrs={'class': INPUT, 'placeholder': 'Enter your full name'}
        ),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={'class': INPUT, 'placeholder': 'Email Address'}
        )
    )


class ContactForm(forms.Form):
    name = forms.CharField(
        max_length=160,
        widget=forms.TextInput(attrs={'class': INPUT, 'placeholder': 'Your name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': INPUT, 'placeholder': 'Your email'})
    )
    subject = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={'class': INPUT, 'placeholder': 'Subject'}),
    )
    message = forms.CharField(
        widget=forms.Textarea(
            attrs={'class': INPUT, 'rows': 5, 'placeholder': 'Share your thoughts now'}
        )
    )

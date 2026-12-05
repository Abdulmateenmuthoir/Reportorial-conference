from django import forms

from .models import (
    AreaCouncil,
    CentralBranch,
    EventSession,
    Institution,
    Registration,
)

INPUT = (
    'w-full rounded-xl border border-ink-200 bg-white px-4 py-3 text-[15px] '
    'text-ink-900 placeholder:text-ink-400 transition '
    'focus:border-accent-9 focus:outline-none focus:ring-2 focus:ring-accent-9/20'
)


class RegistrationForm(forms.ModelForm):
    class Meta:
        model = Registration
        fields = [
            'full_name',
            'email',
            'phone',
            'gender',
            'office',
            'category',
            'institution',
            'institution_other',
            'area_council',
            'area_council_other',
            'central_branch',
            'central_branch_other',
            'department',
            'level',
            'session',
            'medical_notes',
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
            'office': forms.Select(attrs={'class': INPUT}),
            'category': forms.Select(attrs={'class': INPUT, 'id': 'id_category'}),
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
            'central_branch': forms.Select(attrs={'class': INPUT, 'id': 'id_central_branch'}),
            'central_branch_other': forms.TextInput(attrs={
                'class': INPUT,
                'placeholder': 'Type the name of your Central Branch',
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
        }
        labels = {
            'full_name': 'Full name',
            'email': 'Email address',
            'phone': 'Phone number',
            'gender': 'Are you a brother or a sister?',
            'office': 'Office / role in the Society',
            'category': 'Delegate category',
            'institution': 'Higher institution',
            'institution_other': 'Specify your institution',
            'area_council': 'Area Council',
            'area_council_other': 'Specify your Area Council',
            'central_branch': 'Central Branch',
            'central_branch_other': 'Specify your Central Branch',
            'department': 'Department / Course',
            'level': 'Level',
            'session': 'Registering for',
            'medical_notes': 'Medical or dietary needs',
        }
        help_texts = {
            'gender': 'Accommodation at the conference is arranged separately for '
                      'brothers and sisters.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['institution'].queryset = Institution.objects.filter(is_active=True)
        self.fields['institution'].empty_label = 'Select your institution'
        self.fields['area_council'].queryset = AreaCouncil.objects.filter(is_active=True)
        self.fields['area_council'].empty_label = 'Select your Area Council'
        self.fields['central_branch'].queryset = CentralBranch.objects.filter(is_active=True)
        self.fields['central_branch'].empty_label = 'Select your Central Branch'

        open_sessions = EventSession.objects.filter(is_open=True)
        self.fields['session'].queryset = open_sessions
        self.fields['session'].empty_label = None
        self.only_session = open_sessions.first() if open_sessions.count() == 1 else None
        if self.only_session:
            self.fields['session'].initial = self.only_session
            self.fields['session'].required = False

        self.fields['gender'].choices = [
            ('', 'Select one'), *Registration.GENDER_CHOICES,
        ]
        self.fields['office'].choices = [
            ('', 'Select your office / role (optional)'), *Registration.OFFICE_CHOICES,
        ]
        self.fields['category'].choices = [
            ('', 'Select your category'), *Registration.CATEGORY_CHOICES,
        ]

        for name in (
            'office',
            'institution',
            'institution_other',
            'area_council',
            'area_council_other',
            'central_branch',
            'central_branch_other',
            'department',
            'level',
            'medical_notes',
        ):
            self.fields[name].required = False

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_session(self):
        session = self.cleaned_data.get('session')
        return session or self.only_session

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get('category')

        if category == 'higher_institution':
            institution = cleaned.get('institution')
            if not institution:
                self.add_error('institution', 'Please select your higher institution.')
            elif institution.is_other and not (cleaned.get('institution_other') or '').strip():
                self.add_error(
                    'institution_other',
                    'Please type the name of your institution.',
                )
            else:
                cleaned['institution_other'] = (cleaned.get('institution_other') or '').strip()
            cleaned['area_council'] = None
            cleaned['area_council_other'] = ''
            cleaned['central_branch'] = None
            cleaned['central_branch_other'] = ''

        elif category == 'area_council':
            council = cleaned.get('area_council')
            if not council:
                self.add_error('area_council', 'Please select your Area Council.')
            elif council.is_other and not (cleaned.get('area_council_other') or '').strip():
                self.add_error(
                    'area_council_other',
                    'Please type the name of your Area Council.',
                )
            else:
                cleaned['area_council_other'] = (cleaned.get('area_council_other') or '').strip()
            cleaned['institution'] = None
            cleaned['institution_other'] = ''
            cleaned['central_branch'] = None
            cleaned['central_branch_other'] = ''
            cleaned['department'] = ''
            cleaned['level'] = ''

        elif category == 'central_branch':
            branch = cleaned.get('central_branch')
            if not branch:
                self.add_error('central_branch', 'Please select your Central Branch.')
            elif branch.is_other and not (cleaned.get('central_branch_other') or '').strip():
                self.add_error(
                    'central_branch_other',
                    'Please type the name of your Central Branch.',
                )
            else:
                cleaned['central_branch_other'] = (cleaned.get('central_branch_other') or '').strip()
            cleaned['institution'] = None
            cleaned['institution_other'] = ''
            cleaned['area_council'] = None
            cleaned['area_council_other'] = ''
            cleaned['department'] = ''
            cleaned['level'] = ''

        session = cleaned.get('session')
        email = cleaned.get('email')

        if session:
            if not session.is_open:
                raise forms.ValidationError(
                    'Registration for the conference is currently closed.'
                )
            if email and Registration.objects.filter(
                email=email, session=session
            ).exists():
                raise forms.ValidationError(
                    'This email address is already registered for the conference. '
                    'Check your inbox for your ticket, or contact us if you '
                    'believe this is a mistake.'
                )
        return cleaned

    def save(self, commit=True):
        registration = super().save(commit=False)
        registration.status = 'confirmed'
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

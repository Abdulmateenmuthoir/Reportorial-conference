import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Institution(models.Model):
    """A higher-institution branch under the Oyo State Area Unit.

    The list is seeded from the Unit's own branch register and maintained from
    the dashboard, so a new branch does not need a code change. One row is
    flagged `is_other`: picking it reveals a free-text box on the form for a
    delegate whose institution is not yet listed.
    """

    name = models.CharField(max_length=200, unique=True)
    short_name = models.CharField(max_length=60, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_other = models.BooleanField(
        default=False,
        help_text='The "Other" row. Selecting it asks the delegate to type '
                  'their institution. Keep exactly one of these.',
    )
    is_active = models.BooleanField(
        default=True, help_text='Unticked, it disappears from the registration form.'
    )

    class Meta:
        ordering = ['is_other', 'order', 'name']

    def __str__(self):
        return self.name


class AreaCouncil(models.Model):
    """An Area Council of the Unit.

    `name` holds the bare name ("Eleyele"); every display adds the words
    "Area Council" after it, which is how the Unit refers to them.
    """

    name = models.CharField(max_length=160, unique=True)
    order = models.PositiveIntegerField(default=0)
    is_other = models.BooleanField(
        default=False,
        help_text='The "Other" row. Selecting it asks the delegate to type '
                  'their council. Keep exactly one of these.',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['is_other', 'order', 'name']
        verbose_name = 'Area Council'
        verbose_name_plural = 'Area Councils'

    def __str__(self):
        if self.is_other:
            return self.name
        return f'{self.name} Area Council'


class CentralBranch(models.Model):
    """A Central Branch of the Unit.

    `name` holds the bare name ("Saki"); every display adds the words
    "Central Branch" after it unless it is the "Other" row.
    """

    name = models.CharField(max_length=160, unique=True)
    order = models.PositiveIntegerField(default=0)
    is_other = models.BooleanField(
        default=False,
        help_text='The "Other" row. Selecting it asks the delegate to type '
                  'their branch. Keep exactly one of these.',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['is_other', 'order', 'name']
        verbose_name = 'Central Branch'
        verbose_name_plural = 'Central Branches'

    def __str__(self):
        if self.is_other:
            return self.name
        return f'{self.name} Central Branch'


class EventSession(models.Model):
    """A registrable conference session."""

    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    starts_at_label = models.CharField(max_length=80, blank=True)
    venue = models.CharField(max_length=255, blank=True)
    is_open = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    @property
    def confirmed_count(self):
        return self.registrations.filter(
            status__in=['confirmed', 'checked_in']
        ).count()


class Registration(models.Model):
    """One delegate registered for the conference.

    Registration is free: there is no payment step. Delegates pick their
    category (Higher Institution, Area Council, or Central Branch), select
    their branch (or specify Other), and immediately receive a confirmed
    QR ticket by email.
    """

    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('checked_in', 'Checked In'),
        ('cancelled', 'Cancelled'),
    ]

    # A residential conference sleeps delegates on site, so accommodation has
    # to be planned by gender before anyone arrives.
    GENDER_CHOICES = [
        ('brother', 'Brother'),
        ('sister', 'Sister'),
    ]

    CATEGORY_CHOICES = [
        ('higher_institution', 'Higher Institution'),
        ('area_council', 'Area Council'),
        ('central_branch', 'Central Branch'),
    ]

    OFFICE_CHOICES = [
        ('amir_ameerah', 'Amir / Ameerah'),
        ('secretary', 'Secretary'),
        ('pro', 'PRO (Public Relations Officer)'),
        ('executive', 'Executive Member'),
        ('past_leader', 'Past Leader'),
        ('member', 'Member'),
        ('guest', 'Guest / Invited Participant'),
    ]

    reference = models.CharField(max_length=20, unique=True, editable=False)
    ticket_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=40)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    office = models.CharField(
        max_length=30, choices=OFFICE_CHOICES, blank=True,
        help_text='Your office or role in the Society, if applicable.',
    )

    category = models.CharField(
        max_length=25, choices=CATEGORY_CHOICES, default='higher_institution'
    )
    institution = models.ForeignKey(
        Institution, on_delete=models.PROTECT, null=True, blank=True,
        related_name='registrations',
    )
    institution_other = models.CharField(
        max_length=200, blank=True,
        help_text='Filled in only when the delegate picked "Other".',
    )
    area_council = models.ForeignKey(
        AreaCouncil, on_delete=models.PROTECT, null=True, blank=True,
        related_name='registrations',
    )
    area_council_other = models.CharField(max_length=160, blank=True)
    central_branch = models.ForeignKey(
        CentralBranch, on_delete=models.PROTECT, null=True, blank=True,
        related_name='registrations',
    )
    central_branch_other = models.CharField(max_length=160, blank=True)

    department = models.CharField(max_length=200, blank=True)
    level = models.CharField(max_length=40, blank=True)

    session = models.ForeignKey(
        EventSession, on_delete=models.PROTECT, related_name='registrations'
    )
    medical_notes = models.CharField(
        max_length=255, blank=True,
        help_text='Allergies, medication or dietary requirements.',
    )

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')
    qr_code = models.ImageField(upload_to='tickets/', blank=True)
    email_sent = models.BooleanField(
        default=False, help_text='The confirmation ticket email went out.'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['email', 'session'], name='unique_email_per_session'
            )
        ]

    def __str__(self):
        return f'{self.reference} - {self.full_name}'

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = self._generate_reference()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_reference():
        """Human-readable ticket reference, e.g. RC-3F9K2A."""
        prefix = settings.EVENT.get('reference_prefix', 'RC')
        while True:
            candidate = f'{prefix}-{uuid.uuid4().hex[:6].upper()}'
            if not Registration.objects.filter(reference=candidate).exists():
                return candidate

    def get_absolute_url(self):
        return reverse('registration:ticket', args=[self.ticket_uid])

    # ── Display helpers ────────────────────────────────────────────────────

    @property
    def branch_name(self):
        """Human-readable name of the delegate's institution, council, or branch."""
        if self.category == 'higher_institution' and self.institution:
            if self.institution.is_other and self.institution_other:
                return self.institution_other
            return self.institution.name
        if self.category == 'area_council' and self.area_council:
            if self.area_council.is_other and self.area_council_other:
                return f'{self.area_council_other} Area Council'
            return str(self.area_council)
        if self.category == 'central_branch' and self.central_branch:
            if self.central_branch.is_other and self.central_branch_other:
                return f'{self.central_branch_other} Central Branch'
            return str(self.central_branch)
        return '-'

    @property
    def is_verified(self):
        return self.status in ('confirmed', 'checked_in')

    @property
    def ticket_label(self):
        """The word stamped across the ticket."""
        return {
            'confirmed': 'Confirmed',
            'checked_in': 'Checked In',
            'cancelled': 'Cancelled',
        }.get(self.status, self.status.title())

    # ── Transitions ────────────────────────────────────────────────────────

    def check_in(self):
        self.status = 'checked_in'
        self.checked_in_at = timezone.now()
        self.save(update_fields=['status', 'checked_in_at'])

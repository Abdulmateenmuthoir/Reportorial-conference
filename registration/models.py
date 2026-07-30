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
        # "Other" would read badly as "Other Area Council".
        if self.is_other:
            return self.name
        return f'{self.name} Area Council'


class EventSession(models.Model):
    """A registrable session.

    COHIC is one four-day residential camp, so in practice there is a single
    open session. The model is kept because it carries the capacity that the
    registration form enforces, and because the Unit may later want a second
    stream (day delegates, for instance) without a code change.
    """

    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    starts_at_label = models.CharField(max_length=80, blank=True)
    venue = models.CharField(max_length=255, blank=True)
    capacity = models.PositiveIntegerField(default=1000)
    is_open = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    @property
    def confirmed_count(self):
        """Delegates holding a place: verified, or awaiting verification.

        A pending delegate has paid and is waiting on the Unit, so their place
        is held. Counting only verified ones would oversell the camp.
        """
        return self.registrations.filter(
            status__in=['pending', 'confirmed', 'checked_in']
        ).count()

    @property
    def verified_count(self):
        return self.registrations.filter(
            status__in=['confirmed', 'checked_in']
        ).count()

    @property
    def seats_left(self):
        return max(self.capacity - self.confirmed_count, 0)

    @property
    def is_full(self):
        return self.seats_left <= 0

    @property
    def percent_filled(self):
        if not self.capacity:
            return 0
        return min(round(self.confirmed_count / self.capacity * 100), 100)


class Registration(models.Model):
    """One delegate at the camp.

    The Unit does not collect payment through the site. A delegate transfers
    the fee, uploads the receipt here, and lands on `pending`. The dashboard
    shows that receipt beside their details; a member of the team verifies it
    and confirms, and that is what sends the confirmed ticket.
    """

    STATUS_CHOICES = [
        ('pending', 'Pending verification'),
        ('confirmed', 'Confirmed'),
        ('checked_in', 'Checked In'),
        ('rejected', 'Payment rejected'),
        ('cancelled', 'Cancelled'),
    ]

    # A residential camp sleeps delegates on site, so accommodation has to be
    # planned by gender before anyone arrives.
    GENDER_CHOICES = [
        ('brother', 'Brother'),
        ('sister', 'Sister'),
    ]

    reference = models.CharField(max_length=20, unique=True, editable=False)
    ticket_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=40)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)

    institution = models.ForeignKey(
        Institution, on_delete=models.PROTECT, related_name='registrations'
    )
    institution_other = models.CharField(
        max_length=200, blank=True,
        help_text='Filled in only when the delegate picked "Other".',
    )
    area_council = models.ForeignKey(
        AreaCouncil, on_delete=models.PROTECT, related_name='registrations'
    )
    area_council_other = models.CharField(max_length=160, blank=True)

    department = models.CharField(max_length=200, blank=True)
    level = models.CharField(max_length=40, blank=True)

    session = models.ForeignKey(
        EventSession, on_delete=models.PROTECT, related_name='registrations'
    )
    medical_notes = models.CharField(
        max_length=255, blank=True,
        help_text='Allergies, medication or dietary requirements.',
    )

    # ── Payment ────────────────────────────────────────────────────────────
    receipt = models.ImageField(
        upload_to='receipts/',
        help_text='Screenshot or photograph of the transfer receipt.',
    )
    payment_reference = models.CharField(
        max_length=120, blank=True,
        help_text="The bank's transaction reference, if the delegate has it.",
    )
    amount_paid = models.PositiveIntegerField(default=0)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='verified_registrations',
    )
    review_note = models.CharField(
        max_length=255, blank=True,
        help_text='Why a payment was rejected. Included in the email.',
    )

    qr_code = models.ImageField(upload_to='tickets/', blank=True)
    email_sent = models.BooleanField(
        default=False, help_text='The "registration received" email went out.'
    )
    confirmation_sent = models.BooleanField(
        default=False, help_text='The confirmed-ticket email went out.'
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
        """Human-readable ticket reference, e.g. COH-3F9K2A."""
        while True:
            candidate = f'COH-{uuid.uuid4().hex[:6].upper()}'
            if not Registration.objects.filter(reference=candidate).exists():
                return candidate

    def get_absolute_url(self):
        return reverse('registration:ticket', args=[self.ticket_uid])

    # ── Display helpers ────────────────────────────────────────────────────

    @property
    def institution_name(self):
        """What the delegate actually typed, when they picked "Other"."""
        if self.institution.is_other and self.institution_other:
            return self.institution_other
        return self.institution.name

    @property
    def area_council_name(self):
        if self.area_council.is_other and self.area_council_other:
            return f'{self.area_council_other} Area Council'
        return str(self.area_council)

    @property
    def is_verified(self):
        return self.status in ('confirmed', 'checked_in')

    @property
    def ticket_label(self):
        """The word stamped across the ticket."""
        return {
            'pending': 'Pending',
            'confirmed': 'Confirmed',
            'checked_in': 'Checked In',
            'rejected': 'Not valid',
            'cancelled': 'Cancelled',
        }.get(self.status, self.status.title())

    # ── Transitions ────────────────────────────────────────────────────────

    def verify(self, user=None):
        """Payment checked and accepted. This is what makes a ticket valid."""
        self.status = 'confirmed'
        self.verified_at = timezone.now()
        self.verified_by = user if (user and user.is_authenticated) else None
        self.review_note = ''
        self.save(update_fields=[
            'status', 'verified_at', 'verified_by', 'review_note',
        ])

    def reject(self, note='', user=None):
        self.status = 'rejected'
        self.verified_at = timezone.now()
        self.verified_by = user if (user and user.is_authenticated) else None
        self.review_note = note
        self.save(update_fields=[
            'status', 'verified_at', 'verified_by', 'review_note',
        ])

    def check_in(self):
        self.status = 'checked_in'
        self.checked_in_at = timezone.now()
        self.save(update_fields=['status', 'checked_in_at'])

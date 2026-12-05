from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Programme(models.Model):
    """Other programmes run by the Area Unit, showcased on /programmes."""

    CATEGORY_CHOICES = [
        ('convention', 'Conventions & Camps'),
        ('academic', 'Academic & Intellectual'),
        ('dawah', "Da'wah & Tarbiyyah"),
        ('welfare', 'Welfare & Community Service'),
        ('leadership', 'Leadership & Capacity Building'),
        ('tech', 'Technology & Innovation'),
        ('sports', 'Sports & Recreation'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='dawah')
    tagline = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    impact = models.CharField(
        max_length=255, blank=True, help_text='e.g. "800+ delegates since 2019"'
    )
    year_started = models.PositiveIntegerField(null=True, blank=True)
    image = models.ImageField(upload_to='programmes/', blank=True)
    is_flagship = models.BooleanField(
        default=False, help_text='Flagship conference/summit, pinned to the top.'
    )
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['-is_flagship', 'order', 'title']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:220]
        super().save(*args, **kwargs)


class Post(models.Model):
    """News / press releases for the 'Editor's Pick' grid."""

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.CharField(max_length=60, default='Uncategorized')
    excerpt = models.TextField(max_length=400, blank=True)
    body = models.TextField()
    image = models.ImageField(upload_to='posts/', blank=True)
    author = models.CharField(
        max_length=120, default='Reportorial Conference & Business Summit Committee'
    )
    is_editors_pick = models.BooleanField(default=False)
    published_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['-published_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:220]
        super().save(*args, **kwargs)


class Testimonial(models.Model):
    """What delegates and leaders say about the conference and Unit."""

    name = models.CharField(max_length=120)
    role = models.CharField(
        max_length=200, blank=True,
        help_text='e.g. "Amir, The Polytechnic of Ibadan · UaRC Delegate"',
    )
    quote = models.TextField()
    image = models.ImageField(upload_to='testimonials/', blank=True)
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return f'{self.name} - {self.role}' if self.role else self.name


class Speaker(models.Model):
    ROLE_CHOICES = [
        ('chairman', 'Chairman'),
        ('guest', 'Guest Speaker'),
        ('keynote', 'Keynote Speaker'),
        ('lecturer', 'Lecturer'),
        ('facilitator', 'Facilitator'),
        ('panelist', 'Panelist'),
        ('amir', 'Amir / Unit Executive'),
    ]

    name = models.CharField(max_length=160)
    title = models.CharField(
        max_length=200, blank=True, help_text='Their office or affiliation.'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='lecturer')
    topic = models.CharField(
        max_length=255, blank=True,
        help_text='The topic assigned to this speaker at the convention.',
    )
    day = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text='Which day of the camp they speak. Leave blank if not fixed.',
    )
    bio = models.TextField(blank=True)
    image = models.ImageField(upload_to='speakers/', blank=True)
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    @property
    def day_label(self):
        for number, label, date in settings.CAMP_DAYS:
            if number == self.day:
                return f'{label} · {date}'
        return ''


class FAQ(models.Model):
    question = models.CharField(max_length=255)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question


class ScheduleItem(models.Model):
    """One item on the running order.

    The conference runs over three days, so every item carries the day it
    belongs to and the schedule page groups by it. Day numbers and their dates
    live in settings.CAMP_DAYS, which is the single place to change them.
    """

    DAY_CHOICES = [(number, f'{label}: {date}')
                   for number, label, date in settings.CAMP_DAYS]

    day = models.PositiveSmallIntegerField(choices=DAY_CHOICES, default=1)
    time_label = models.CharField(max_length=60, help_text='e.g. "6:00 AM"')
    title = models.CharField(max_length=200)
    description = models.CharField(max_length=300, blank=True)
    venue = models.CharField(max_length=160, blank=True)
    order = models.PositiveIntegerField(
        default=0, help_text='Position within the day.'
    )

    class Meta:
        ordering = ['day', 'order']

    def __str__(self):
        return f'Day {self.day} · {self.time_label} - {self.title}'

    @property
    def day_label(self):
        for number, label, date in settings.CAMP_DAYS:
            if number == self.day:
                return label
        return f'Day {self.day}'

    @property
    def day_date(self):
        for number, label, date in settings.CAMP_DAYS:
            if number == self.day:
                return date
        return ''


class GalleryAlbum(models.Model):
    """A grouping for gallery photographs, usually one per edition."""

    name = models.CharField(max_length=160, help_text='e.g. "UaRC 2026"')
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    description = models.CharField(max_length=300, blank=True)
    year = models.PositiveIntegerField(null=True, blank=True)
    cover = models.ImageField(
        upload_to='gallery/covers/', blank=True,
        help_text='Optional. Left empty, the first photo in the album is used.',
    )
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', '-year', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:180]
        super().save(*args, **kwargs)

    @property
    def cover_image(self):
        """The chosen cover, or the first published photo, or None."""
        if self.cover:
            return self.cover
        first = self.images.filter(is_published=True).first()
        return first.image if first else None


class GalleryImage(models.Model):
    """One photograph on /gallery/."""

    album = models.ForeignKey(
        GalleryAlbum, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='images',
        help_text='Optional. Photos without an album still appear in the gallery.',
    )
    image = models.ImageField(upload_to='gallery/')
    caption = models.CharField(max_length=250, blank=True)
    credit = models.CharField(max_length=120, blank=True, help_text='Photographer, if credited.')
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-uploaded_at']

    def __str__(self):
        if self.caption:
            return self.caption
        # Bulk-uploaded photos have no caption; the filename is what the team
        # recognises in a list or a delete confirmation.
        return self.image.name.rsplit('/', 1)[-1] if self.image else f'Photo {self.pk}'

    @property
    def alt(self):
        return self.caption or (self.album.name if self.album else 'MSSN Oyo State Area Unit photograph')


class Subscriber(models.Model):
    full_name = models.CharField(max_length=160, blank=True)
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-subscribed_at']

    def __str__(self):
        return self.email


class ContactMessage(models.Model):
    name = models.CharField(max_length=160)
    email = models.EmailField()
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)
    is_handled = models.BooleanField(default=False)

    class Meta:
        ordering = ['-sent_at']

    def __str__(self):
        return f'{self.name} - {self.subject or "No subject"}'

"""Which content models the dashboard can edit, and how each one is listed.

Everything the organising team adds during the run-up to the convention is
declared here. One entry gives you a list page, a create form, an edit form and
a delete confirmation, so adding a new model later is a few lines rather than a
new set of views and templates.

Two keys are optional: `thumb` names an image field to preview in the list, and
`extra_action` adds a second button beside "Add ..." for anything the generic
form cannot do (the gallery's multi-file upload, for instance).
"""

from core.models import (
    FAQ,
    ContactMessage,
    GalleryAlbum,
    GalleryImage,
    Post,
    Programme,
    ScheduleItem,
    Speaker,
    Subscriber,
    Testimonial,
)
from registration.models import AreaCouncil, EventSession, Institution

CONTENT = {
    'speakers': {
        'model': Speaker,
        'label': 'Speakers',
        'singular': 'speaker',
        'help': 'Names and their assigned topics. They appear on /schedule/ '
                'once published; unpublished slots stay hidden.',
        'fields': ['name', 'title', 'role', 'topic', 'day', 'bio', 'image',
                   'order', 'is_published'],
        'columns': [('name', 'Name'), ('topic', 'Topic'), ('role', 'Role'),
                    ('day', 'Day')],
        'search': ['name', 'title', 'topic', 'bio'],
        'published_field': 'is_published',
    },
    'schedule': {
        'model': ScheduleItem,
        'label': 'Camp schedule',
        'singular': 'schedule item',
        'help': 'The running order for each of the four days, shown on '
                '/schedule/. Set the day, then the position within it.',
        'fields': ['day', 'time_label', 'title', 'description', 'venue', 'order'],
        'columns': [('day', 'Day'), ('time_label', 'Time'), ('title', 'Item'),
                    ('venue', 'Venue')],
        'search': ['title', 'description', 'time_label', 'venue'],
        'published_field': None,
    },
    'institutions': {
        'model': Institution,
        'label': 'Institutions',
        'singular': 'institution',
        'help': 'The dropdown on the registration form. Keep exactly one row '
                'ticked as "Other"; that is the one that asks a delegate to '
                'type their own.',
        'fields': ['name', 'short_name', 'order', 'is_other', 'is_active'],
        'columns': [('name', 'Institution'), ('short_name', 'Short name'),
                    ('order', 'Order')],
        'search': ['name', 'short_name'],
        'published_field': 'is_active',
    },
    'area-councils': {
        'model': AreaCouncil,
        'label': 'Area Councils',
        'singular': 'Area Council',
        'help': 'The second dropdown on the registration form. Enter the bare '
                'name ("Eleyele"); the words "Area Council" are added for you.',
        'fields': ['name', 'order', 'is_other', 'is_active'],
        'columns': [('__str__', 'Area Council'), ('order', 'Order')],
        'search': ['name'],
        'published_field': 'is_active',
    },
    'programmes': {
        'model': Programme,
        'label': 'Programmes',
        'singular': 'programme',
        'help': "The Area Unit's other programmes, shown on /programmes/.",
        'fields': ['title', 'category', 'tagline', 'description', 'impact',
                   'year_started', 'image', 'is_flagship', 'order', 'is_published'],
        'columns': [('title', 'Title'), ('category', 'Category'), ('impact', 'Impact')],
        'search': ['title', 'tagline', 'description'],
        'published_field': 'is_published',
    },
    'press': {
        'model': Post,
        'label': 'Press & news',
        'singular': 'post',
        'help': 'Announcements and press releases, shown on /press/.',
        'fields': ['title', 'category', 'excerpt', 'body', 'image', 'author',
                   'is_editors_pick', 'published_at', 'is_published'],
        'columns': [('title', 'Title'), ('category', 'Category'),
                    ('published_at', 'Published')],
        'search': ['title', 'excerpt', 'body'],
        'published_field': 'is_published',
    },
    'gallery': {
        'model': GalleryImage,
        'label': 'Gallery',
        'singular': 'photo',
        'help': 'Photographs shown on /gallery/. Use Upload photos to add a '
                'whole batch at once, then caption them here.',
        'fields': ['image', 'album', 'caption', 'credit', 'order', 'is_published'],
        'columns': [('caption', 'Caption'), ('album', 'Album'),
                    ('uploaded_at', 'Uploaded')],
        'search': ['caption', 'credit', 'album__name'],
        'published_field': 'is_published',
        'thumb': 'image',
        'extra_action': {'url': 'dashboard:gallery_upload', 'label': 'Upload photos'},
    },
    'gallery-albums': {
        'model': GalleryAlbum,
        'label': 'Gallery albums',
        'singular': 'album',
        'help': 'Groups the gallery into editions. Hiding an album hides every '
                'photo in it.',
        'fields': ['name', 'description', 'year', 'cover', 'order', 'is_published'],
        'columns': [('name', 'Album'), ('year', 'Year')],
        'search': ['name', 'description'],
        'published_field': 'is_published',
        'thumb': 'cover_image',      # falls back to the album's first photo
    },
    'testimonials': {
        'model': Testimonial,
        'label': 'What people say',
        'singular': 'testimonial',
        'help': 'Voices from previous editions of COHIC, shown on the home page.',
        'fields': ['name', 'role', 'quote', 'image', 'order', 'is_published'],
        'columns': [('name', 'Name'), ('role', 'Role')],
        'search': ['name', 'role', 'quote'],
        'published_field': 'is_published',
    },
    'faqs': {
        'model': FAQ,
        'label': 'FAQs',
        'singular': 'FAQ',
        'help': 'Questions shown on /faq/ and in the home-page accordion.',
        'fields': ['question', 'answer', 'order', 'is_published'],
        'columns': [('question', 'Question')],
        'search': ['question', 'answer'],
        'published_field': 'is_published',
    },
    'sessions': {
        'model': EventSession,
        'label': 'Capacity',
        'singular': 'session',
        'help': 'Capacity here is what the registration form enforces. It '
                'counts pending delegates too, since they have already paid. '
                'Lowering it below the number already booked cancels nobody.',
        'fields': ['name', 'slug', 'description', 'starts_at_label', 'venue',
                   'capacity', 'is_open', 'order'],
        'columns': [('name', 'Session'), ('capacity', 'Capacity'), ('venue', 'Venue')],
        'search': ['name', 'venue'],
        'published_field': None,
    },
}

# Read-only collections: things the public submits, which staff review.
INBOX = {
    'messages': {'model': ContactMessage, 'label': 'Contact messages'},
    'subscribers': {'model': Subscriber, 'label': 'Newsletter subscribers'},
}


def get_content(slug):
    """Look up a registry entry, or None if the slug is not registered."""
    return CONTENT.get(slug)

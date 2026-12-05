"""Which content models the dashboard can edit, and how each one is listed."""

from core.models import (
    FAQ,
    GalleryAlbum,
    GalleryImage,
    Post,
    Programme,
    ScheduleItem,
    Speaker,
    Testimonial,
)
from registration.models import AreaCouncil, CentralBranch, Institution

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
        'label': 'Conference schedule',
        'singular': 'schedule item',
        'help': 'The running order for each of the three days, shown on '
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
        'help': 'Shown on the registration form when a delegate picks Higher '
                'Institution. Keep exactly one row ticked as "Other".',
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
        'help': 'Shown when a delegate picks Area Council. Enter the bare '
                'name ("Eleyele"); the words "Area Council" are added for you.',
        'fields': ['name', 'order', 'is_other', 'is_active'],
        'columns': [('__str__', 'Area Council'), ('order', 'Order')],
        'search': ['name'],
        'published_field': 'is_active',
    },
    'central-branches': {
        'model': CentralBranch,
        'label': 'Central Branches',
        'singular': 'Central Branch',
        'help': 'Shown when a delegate picks Central Branch. Enter the bare '
                'name ("Saki"); the words "Central Branch" are added for you.',
        'fields': ['name', 'order', 'is_other', 'is_active'],
        'columns': [('__str__', 'Central Branch'), ('order', 'Order')],
        'search': ['name'],
        'published_field': 'is_active',
    },
    'programmes': {
        'model': Programme,
        'label': 'Programmes',
        'singular': 'programme',
        'help': "The Area Unit's programmes and Business Summit tracks, shown on /programmes/.",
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
        'thumb': 'cover_image',
    },
    'testimonials': {
        'model': Testimonial,
        'label': 'What people say',
        'singular': 'testimonial',
        'help': 'Voices from members and previous conferences, shown on the home page.',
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
}


def get_content(slug):
    """Look up a registry entry, or None if the slug is not registered."""
    return CONTENT.get(slug)

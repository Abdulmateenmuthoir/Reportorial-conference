from django.contrib import admin

from .models import (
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


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'is_flagship', 'year_started', 'is_published')
    list_filter = ('category', 'is_flagship', 'is_published')
    list_editable = ('is_published',)
    search_fields = ('title', 'description')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'published_at', 'is_editors_pick', 'is_published')
    list_filter = ('category', 'is_editors_pick', 'is_published')
    list_editable = ('is_published',)
    search_fields = ('title', 'body')
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'published_at'


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'order', 'is_published')
    list_editable = ('order', 'is_published')


@admin.register(Speaker)
class SpeakerAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'topic', 'day', 'order', 'is_published')
    list_filter = ('role', 'day', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('name', 'title', 'topic', 'bio')


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'order', 'is_published')
    list_editable = ('order', 'is_published')


@admin.register(ScheduleItem)
class ScheduleItemAdmin(admin.ModelAdmin):
    list_display = ('day', 'time_label', 'title', 'venue', 'order')
    list_filter = ('day',)
    list_editable = ('order',)
    search_fields = ('title', 'description')


class GalleryImageInline(admin.TabularInline):
    model = GalleryImage
    extra = 3
    fields = ('image', 'caption', 'credit', 'order', 'is_published')


@admin.register(GalleryAlbum)
class GalleryAlbumAdmin(admin.ModelAdmin):
    list_display = ('name', 'year', 'order', 'is_published')
    list_editable = ('order', 'is_published')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [GalleryImageInline]


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'album', 'order', 'is_published', 'uploaded_at')
    list_filter = ('album', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('caption', 'credit')
    readonly_fields = ('uploaded_at',)


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'full_name', 'subscribed_at')
    search_fields = ('email', 'full_name')
    readonly_fields = ('subscribed_at',)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'sent_at', 'is_handled')
    list_filter = ('is_handled',)
    list_editable = ('is_handled',)
    readonly_fields = ('sent_at',)

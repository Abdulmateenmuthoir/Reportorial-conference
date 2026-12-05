from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from registration.forms import ContactForm, SubscriberForm
from registration.models import AreaCouncil, CentralBranch, EventSession, Institution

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

GALLERY_PAGE_SIZE = 24


def grouped_schedule():
    """The running order, split into the four days of the camp.

    Returns [(number, label, date, [items]), ...] so a template can print each
    day as its own timeline without any grouping logic of its own.
    """
    items = list(ScheduleItem.objects.all())
    days = []
    for number, label, date in settings.CAMP_DAYS:
        days.append((number, label, date,
                     [item for item in items if item.day == number]))
    return days


def home(request):
    context = {
        'programmes': Programme.objects.filter(is_published=True)[:6],
        'posts': Post.objects.filter(is_published=True)[:3],
        'testimonials': Testimonial.objects.filter(is_published=True),
        'speakers': Speaker.objects.filter(is_published=True)[:8],
        'faqs': FAQ.objects.filter(is_published=True),
        'speakers_count': Speaker.objects.filter(is_published=True).count(),
        'institutions_count': Institution.objects.filter(
            is_active=True, is_other=False
        ).count(),
        'councils_count': AreaCouncil.objects.filter(
            is_active=True, is_other=False
        ).count(),
        'branches_count': CentralBranch.objects.filter(
            is_active=True, is_other=False
        ).count(),
    }
    return render(request, 'core/home.html', context)


def about(request):
    return render(request, 'core/about.html', {
        'testimonials': Testimonial.objects.filter(is_published=True)[:3],
        'institutions_count': Institution.objects.filter(
            is_active=True, is_other=False
        ).count(),
        'councils_count': AreaCouncil.objects.filter(
            is_active=True, is_other=False
        ).count(),
        'branches_count': CentralBranch.objects.filter(
            is_active=True, is_other=False
        ).count(),
    })


def unit(request):
    """The Muslim Students' Society of Nigeria, Oyo State Area Unit."""
    return render(request, 'core/unit.html', {
        'programmes': Programme.objects.filter(is_published=True),
        'institutions': Institution.objects.filter(is_active=True, is_other=False),
        'councils': AreaCouncil.objects.filter(is_active=True, is_other=False),
        'central_branches': CentralBranch.objects.filter(is_active=True, is_other=False),
    })


def programmes(request):
    qs = Programme.objects.filter(is_published=True)
    category = request.GET.get('category')
    if category:
        qs = qs.filter(category=category)
    return render(request, 'core/programmes.html', {
        'programmes': qs,
        'categories': Programme.CATEGORY_CHOICES,
        'active_category': category,
    })


def programme_detail(request, slug):
    programme = get_object_or_404(Programme, slug=slug, is_published=True)
    return render(request, 'core/programme_detail.html', {
        'programme': programme,
        'others': Programme.objects.filter(is_published=True).exclude(pk=programme.pk)[:3],
    })


def events(request):
    return render(request, 'core/events.html', {
        'days': grouped_schedule(),
        'sessions': EventSession.objects.filter(is_open=True),
        'speakers': Speaker.objects.filter(is_published=True),
    })


def gallery(request):
    """Photographs from past editions, optionally filtered to one album."""
    images = (
        GalleryImage.objects.filter(is_published=True)
        .select_related('album')
        # A hidden album takes its photos with it, even though each photo
        # carries its own published flag.
        .filter(Q(album__isnull=True) | Q(album__is_published=True))
    )

    albums = GalleryAlbum.objects.filter(is_published=True)
    requested = request.GET.get('album')
    active_album = albums.filter(slug=requested).first() if requested else None
    if active_album:
        images = images.filter(album=active_album)

    return render(request, 'core/gallery.html', {
        'page_obj': Paginator(images, GALLERY_PAGE_SIZE).get_page(request.GET.get('page')),
        'albums': albums,
        'active_album': active_album,
        'total': images.count(),
    })


def blog(request):
    return render(request, 'core/blog.html', {
        'posts': Post.objects.filter(is_published=True),
    })


def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug, is_published=True)
    return render(request, 'core/post_detail.html', {
        'post': post,
        'related': Post.objects.filter(is_published=True).exclude(pk=post.pk)[:3],
    })


def donate(request):
    return render(request, 'core/donate.html')


def faq(request):
    return render(request, 'core/faq.html', {
        'faqs': FAQ.objects.filter(is_published=True),
    })


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            ContactMessage.objects.create(**form.cleaned_data)
            try:
                send_mail(
                    subject=f'[Website] {form.cleaned_data["subject"] or "New message"}',
                    message=(
                        f'From: {form.cleaned_data["name"]} <{form.cleaned_data["email"]}>\n\n'
                        f'{form.cleaned_data["message"]}'
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[settings.EVENT['email']],
                    fail_silently=True,
                )
            except Exception:
                pass
            messages.success(
                request, 'Thank you. Your message has reached us. We will respond shortly.'
            )
            return redirect('core:contact')
        messages.error(request, 'Please check the form and try again.')
    return render(request, 'core/contact.html', {'form': form})


def subscribe(request):
    """Newsletter signup, posted from the footer block on any page."""
    if request.method != 'POST':
        return redirect('core:home')

    form = SubscriberForm(request.POST)
    if form.is_valid():
        _, created = Subscriber.objects.get_or_create(
            email=form.cleaned_data['email'].strip().lower(),
            defaults={'full_name': form.cleaned_data.get('full_name', '')},
        )
        if created:
            messages.success(
                request, 'You have successfully subscribed to our newsletter.'
            )
        else:
            messages.success(request, 'You are already on the list. Thank you.')
    else:
        messages.error(request, 'Please enter a valid email address.')

    # Return the subscriber to the page they came from, but never off-site.
    referer = request.META.get('HTTP_REFERER', '')
    if referer and url_has_allowed_host_and_scheme(
        referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(referer)
    return redirect('core:home')

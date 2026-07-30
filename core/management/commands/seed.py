"""Populate the site with COHIC's starting content.

Idempotent, safe to run more than once.

    python manage.py seed

The institution and Area Council lists are the Unit's own registers, and they
are what the registration dropdowns are built from, so this command is not
just demo data, it is required before anyone can register.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import (
    FAQ,
    GalleryAlbum,
    Post,
    Programme,
    ScheduleItem,
    Speaker,
    Testimonial,
)
from registration.models import AreaCouncil, EventSession, Institution

# ── A. Higher-institution branches ─────────────────────────────────────────
# The Unit's branch register, in its own order. Levies are deliberately not
# stored here: the site collects one flat delegate fee, and branch levies are
# the Unit's internal business.
INSTITUTIONS = [
    'University of Ibadan',
    'The Polytechnic of Ibadan',
    'University College Hospital',
    'Abiola Ajimobi Technical University',
    'Institute of Agricultural Research and Training (IAR&T)',
    'Lead City University, Ibadan',
    'SAF Polytechnic',
    'Ajayi Crowther University, Oyo',
    'Atiba University, Oyo',
    'Ayede Polytechnic',
    'BN Ballo College of Arts and Islamic Sciences',
    'Ibadan City Polytechnic',
    'Iseyin College of Technology, Iseyin',
    'Kharashi Memorial Arabic School',
    'Kola Daisi University, Ibadan',
    'Mufutau Lanihun College of Education, Ibadan',
    'Tower Polytechnic, Ibadan',
    'Federal College of Education (Special), Oyo',
    'Oyo State College of Nursing & Midwifery, Eleyele',
    "Murthadha College of Education (MURICOED), Olodo Ibadan",
    'The Oke-Ogun Polytechnic, Saki',
    'Best Legacy College of Education, Ogbomoso',
    'Adeseun Ogundoyin Polytechnic, Eruwa',
    'Ladoke Akintola University of Technology (LAUTECH)',
    'Federal College of Forestry, Ibadan',
    'St. Winifred Inn. Institute, Ibadan',
    'College of Agriculture, Igboora',
    "Dawah Institute, Ibadan",
    'Federal School of Statistics, Sasa',
    'Oyo State College of Cooperative, Ilora',
    'Emmanuel Alayande University of Education, Oyo',
    "Ma'hdu-L-Arabiy, Ibadan",
    'Oyo State College of Health Science & Technology, Eleyele',
    'National Open University of Nigeria',
    'Federal Co-operative College, Ibadan',
    'Al-Ibadan College of Education',
    'Oyo State College of Education, Lanlate',
    'College of Health Technology, Okeho',
    'Federal College of Education, Kishi',
    'Ajorosun College of Health Technology',
    'Adekunle Ajasin University, Ibadan Study Centre',
    'Cooperative College, Oyo',
    'Federal College of Education, Kontagora, Oke-Ogun Study Centre (DLP)',
    'Federal Polytechnic, Ayede',
    'Federal School of Survey, Oyo',
    'Federal University of Agriculture and Technology, Okeho',
]

# ── C. Area Councils ───────────────────────────────────────────────────────
# Bare names only: the model adds "Area Council" to every display.
AREA_COUNCILS = [
    'Eleyele',
    'Sango',
    'Agodi Gate',
    'Akinyele',
    'Apata/Odo Ona',
    'Aperin Elekuro',
    'Iseyin',
    'Kajola',
    'Molete/Oke-Ado',
    'Ogbomoso',
    'Old Irepo',
    'Afijio',
    'Saki (Ifedapo)',
    'Ibarapa',
    'Lagelu',
    'Oyo',
]

SESSIONS = [
    {
        'slug': 'cohic-2026-camp',
        'name': 'COHIC 2026 Full Camp',
        'starts_at_label': 'Arrival from 10:00 AM, Thursday 10th September',
        'venue': 'Federal College of Education (Special), Oyo',
        'capacity': 1000,
        'order': 1,
        'description': (
            'The full four-day residential convention. Delegates sleep on site '
            'from Thursday to Sunday. The ₦3,000 delegate fee covers the whole camp.'
        ),
    },
]

PROGRAMMES = [
    {
        'title': "Council of Higher Institutions' Convention (COHIC)",
        'category': 'convention',
        'is_flagship': True,
        'order': 0,
        'tagline': 'The annual four-day residential convention of every '
                   'higher-institution branch in Oyo State.',
        'impact': 'Delegates from 40+ campuses, every year',
        'description': (
            "The largest programme the Area Unit runs. Once a year every "
            "higher-institution branch sends delegates to a single camp, under a "
            "single theme, for four residential days of lectures, tarbiyyah, "
            "technology sessions and council business.\n\n"
            "It is deliberately residential. Delegates arrive on Thursday and "
            "leave on Sunday, and the relationships built between campuses in "
            "those four days are as much the point as the sessions themselves."
        ),
    },
    {
        'title': 'Tech4Ummah',
        'category': 'tech',
        'order': 1,
        'tagline': 'Practical technology training for students across the Unit.',
        'description': (
            'Hands-on technology sessions for members: software development, '
            'design, data and digital media. Skills taught to be used, not just '
            'discussed.\n\n'
            'The programme runs as a track inside the convention and as '
            'standalone workshops on campuses through the year.'
        ),
    },
    {
        'title': "Da'wah & Tarbiyyah Programme",
        'category': 'dawah',
        'order': 2,
        'tagline': "Weekly ta'aleem, halaqah and campus outreach across Oyo State.",
        'description': (
            "The continuous work of the Unit: study circles, weekly ta'aleem, "
            "Qur'anic and Arabic classes, and outreach on and around campuses.\n\n"
            'Coordinated centrally by the Unit and delivered by the branches and '
            'Area Councils in their own localities.'
        ),
    },
    {
        'title': 'Students Welfare & Support Scheme',
        'category': 'welfare',
        'order': 3,
        'tagline': 'Helping members in genuine need stay in school.',
        'description': (
            'Support for members facing hardship: assistance towards fees and '
            'materials, subsidised delegate places at the convention, medical '
            'support, and help for students far from home.\n\n'
            'Funded by member contributions and by donations from alumni and '
            'well-wishers of the Unit.'
        ),
    },
    {
        'title': 'Leadership Training Programme',
        'category': 'leadership',
        'order': 4,
        'tagline': 'Preparing branch and council executives for the work.',
        'description': (
            'Training for incoming branch and Area Council executives: '
            'administration, record keeping, finance, event management and public '
            'speaking.\n\n'
            'Every executive turns over annually, so this runs annually too. It '
            'is how institutional memory survives graduation.'
        ),
    },
    {
        'title': 'Academic Support & Career Guidance',
        'category': 'academic',
        'order': 5,
        'tagline': 'Tutorials, past-question banks and career mentoring.',
        'description': (
            'Peer tutorials, shared study materials and past-question banks '
            'organised through the branches, plus career sessions with '
            'professionals and alumni working in the field.\n\n'
            'Aimed particularly at first-year students and at those in their '
            'final year deciding what comes next.'
        ),
    },
]

# ── The four days ──────────────────────────────────────────────────────────
# (day, time, title, description). A skeleton the team edits from the
# dashboard as the programme firms up.
SCHEDULE = [
    # Day 1: Thursday
    (1, '10:00 AM', 'Arrival & Accreditation',
     'Delegates arrive; QR tickets scanned and accommodation allocated.'),
    (1, '1:00 PM', 'Zuhr & Lunch', 'First meal service of the camp.'),
    (1, '4:00 PM', 'Asr & Settling In', 'Delegates settle into their quarters.'),
    (1, '6:30 PM', 'Opening Ceremony',
     'Recitation, welcome address by the Amir, and declaration of the convention open.'),
    (1, '8:00 PM', 'Keynote Address',
     'The theme of the convention introduced and framed for the four days.'),
    (1, '10:00 PM', 'Isha & Lights Out', 'Night meal, then rest.'),

    # Day 2: Friday
    (2, '5:00 AM', 'Tahajjud & Subh', 'Night prayer and dawn congregation.'),
    (2, '7:00 AM', 'Morning Meal', 'Breakfast service.'),
    (2, '9:00 AM', 'Plenary Lecture I', 'First of the main lectures on the theme.'),
    (2, '11:00 AM', 'Preparation for Jumuah', ''),
    (2, '1:00 PM', 'Jumuah Service', 'Congregational Friday prayer and khutbah.'),
    (2, '2:30 PM', 'Afternoon Meal', ''),
    (2, '4:00 PM', 'Technology Track: Session I',
     'Hands-on workshop. Bring a laptop if you have one.'),
    (2, '6:30 PM', 'Inter-Institution Sports & Recreation',
     'Branches meet branches. The fastest way to make forty campuses one council.'),
    (2, '9:00 PM', 'Night Meal & Halaqah', ''),

    # Day 3: Saturday
    (3, '5:00 AM', 'Tahajjud & Subh', ''),
    (3, '7:00 AM', 'Morning Meal', ''),
    (3, '9:00 AM', 'Plenary Lecture II', 'Second main lecture on the theme.'),
    (3, '11:00 AM', 'Panel Session',
     'Branch executives and invited guests in open discussion.'),
    (3, '1:30 PM', 'Zuhr & Afternoon Meal', ''),
    (3, '3:30 PM', 'Technology Track: Session II',
     'Building on the first workshop; project work in teams.'),
    (3, '6:00 PM', 'Council Business',
     'Reports from the higher-institution branches and Area Councils.'),
    (3, '8:30 PM', 'Cultural & Talent Night',
     'Presentations from the branches.'),
    (3, '10:30 PM', 'Night Meal & Lights Out', ''),

    # Day 4: Sunday
    (4, '5:00 AM', 'Tahajjud & Subh', ''),
    (4, '7:00 AM', 'Morning Meal', ''),
    (4, '9:00 AM', 'Closing Lecture', 'The theme drawn together.'),
    (4, '10:30 AM', 'Awards & Recognition',
     'Recognition of outstanding branches, councils and delegates.'),
    (4, '11:30 AM', 'Communiqué & Vote of Thanks',
     'The resolutions of the convention read, and closing remarks.'),
    (4, '1:00 PM', 'Zuhr, Final Meal & Departure',
     'Last meal service, group photograph, and delegates depart.'),
]

FAQS = [
    ('How much is the delegate fee, and what does it cover?',
     'The fee is ₦3,000 per delegate. It covers the whole four-day camp, '
     'including accommodation on site and meals. There is nothing further to pay '
     'at the gate.'),
    ('How do I pay?',
     'By bank transfer to the Unit account: 0004152778, MSSN OYO AREA UNIT, Jaiz '
     'Bank. Use your full name as the narration, keep the receipt, and upload it '
     'when you register on this website. The site does not take card payments.'),
    ('Why does my ticket say "Pending"?',
     'Because a person, not a machine, checks every payment. When you register '
     'you get your ticket immediately with a Pending stamp, which means your '
     'place is held while we verify the receipt you uploaded. Once verified we '
     'email you a confirmed ticket, and that is the one that admits you.'),
    ('How long does verification take?',
     'Usually within a day or two. If you have not heard from us after that, '
     'email us quoting your reference number, which begins with COH-.'),
    ('My institution is not in the dropdown. What do I do?',
     'Choose "Other" at the bottom of the list and type the name of your '
     'institution in the box that appears. It is a required question, so please '
     'do fill it in.'),
    ('What is the difference between my institution and my Area Council?',
     'Your institution is your campus branch. Your Area Council is the '
     'geographic council you belong to within Oyo State, based on where you '
     'live. Registration asks for both, and both are required.'),
    ('Is it a camp or a day event?',
     'It is a camp. Delegates sleep on site for all four days, from Thursday '
     '10th to Sunday 13th September. You are not expected to travel back and '
     'forth.'),
    ('What should I bring?',
     'Bedding (a mat and a light blanket), toiletries, a towel, a modest change '
     'of clothes for four days, your prayer items, any medication you take, and '
     'your ticket. Bring a laptop if you want to take part in the technology '
     'sessions.'),
    ('How does the meal ticket work?',
     'Every delegate ticket has a meal card printed on the back: four days by '
     'three services: morning, afternoon and night. The catering team ticks a '
     'box at each service. Print your ticket double-sided and bring it with you.'),
    ('How does the QR ticket work at the gate?',
     'Your ticket carries a unique QR code. It is scanned on arrival and admits '
     'one delegate. A Pending ticket will not scan through, so settle your payment '
     'verification before you travel.'),
    ('Can I attend if I am not a student in Oyo State?',
     'The convention is for the higher-institution branches under the Oyo State '
     'Area Unit. If you are outside the State but want to attend, write to us '
     'and we will advise.'),
    ('How can I sponsor or partner with COHIC?',
     'We welcome partnership. Please write to us with details of your '
     'organisation and we will send the sponsorship prospectus.'),
]

TESTIMONIALS = [
    ('Abdulrahman Ololade', 'Delegate, The Polytechnic of Ibadan · COHIC 2025',
     'I came expecting lectures and left with a network. Four days sleeping in '
     'the same hall as brothers from campuses I had only ever heard of does '
     'something no one-day conference can do.'),
    ('Fatimah Adegoke', 'Delegate, Emmanuel Alayande University of Education · COHIC 2025',
     'The tarbiyyah sessions were the heart of it for me. You are away from '
     'everything for four days, and that space is where the reflection actually '
     'happens.'),
    ('Ibrahim Salaudeen', 'Branch Amir, Federal College of Education (Special), Oyo',
     'What I took back to my branch was practical: how to run our records, how '
     'to plan a programme properly. Our whole executive attended and it changed '
     'how we work.'),
    ('Khadijah Oyelaran', 'Delegate, Lead City University · COHIC 2025',
     'The technology track was not a talk, it was a workshop. I built something '
     'over those two sessions and I am still using what I learned.'),
]

POSTS = [
    ('COHIC 2026 Announced for 10th – 13th September at FCE (Special), Oyo',
     'Announcement',
     "The Council of Higher Institutions' Convention returns from Thursday 10th "
     'to Sunday 13th September 2026 at the Federal College of Education '
     '(Special), Oyo.',
     "The Muslim Students' Society of Nigeria, Oyo State Area Unit, has announced "
     "that the Council of Higher Institutions' Convention (COHIC) 2026 will hold "
     'from Thursday 10th to Sunday 13th September 2026 at the Federal College of '
     'Education (Special), Oyo.\n\n'
     'The convention holds under the theme "Fides Deformata" and gathers '
     'delegates from every higher-institution branch under the Area Unit for four '
     'residential days.\n\n'
     'As in previous editions, COHIC is a camp rather than a day event: delegates '
     'sleep on site for the duration. The programme covers plenary lectures, '
     'tarbiyyah sessions, council business, inter-institution recreation and a '
     'hands-on technology track.\n\n'
     'The delegate fee is ₦3,000, covering accommodation and meals for the whole '
     'camp. Registration is now open on this website: delegates transfer the fee '
     'to the Unit account, upload their receipt, and receive a ticket which is '
     'confirmed once the payment is verified.'),

    ('Registration Opens for COHIC 2026', 'Announcement',
     'Delegates can now register online, upload their payment receipt, and '
     'receive a ticket with a meal card for the four days.',
     'Registration for COHIC 2026 is open.\n\n'
     'The process is deliberately simple. Transfer the ₦3,000 delegate fee to '
     '0004152778 (MSSN OYO AREA UNIT, Jaiz Bank), using your full name as the '
     'narration. Then complete the registration form on this website and upload '
     'a screenshot or photograph of your receipt.\n\n'
     'You will receive your ticket by email immediately. It carries a "Pending" '
     'stamp while the Media and Publicity Committee verifies your payment against '
     'the account. Once verified, a confirmed ticket is emailed to you, and that '
     'is the ticket that admits you at the camp gate.\n\n'
     'Every ticket also carries a meal card on its reverse: four days by three '
     'services, ticked off by the catering team at each meal. Print your ticket '
     'double-sided and bring it with you.\n\n'
     'Places are limited by the capacity of the venue, and they are allocated in '
     'the order registrations are received.'),

    ('A Technology Track at This Year\'s Convention', 'Perspective',
     'Why the Unit is putting hands-on technology sessions alongside the '
     'lectures at COHIC 2026.',
     'One of the additions to this year\'s convention is a dedicated technology '
     'track, running across two working sessions.\n\n'
     'The reasoning is straightforward. A great many of our members will graduate '
     'into a job market that assumes digital skills they were never taught, and a '
     'four-day camp with forty campuses in one place is an unusually efficient '
     'setting in which to teach them.\n\n'
     'These are workshops, not talks. Delegates work in teams and build '
     'something, and those who bring a laptop will get the most from it.\n\n'
     'The track sits alongside the plenary lectures and tarbiyyah sessions rather '
     'than replacing any of them. The convention has always been about forming '
     'people; this is part of the same work.'),
]

# Empty albums, so the gallery has somewhere to put photos on day one.
GALLERY_ALBUMS = [
    ('COHIC 2026', 2026, 'Photographs from this year\'s convention.', 0),
    ('Previous Editions', 2025, 'COHIC in earlier years.', 1),
    ('Unit Programmes', None,
     "Da'wah, welfare and training programmes through the year.", 2),
]

# Speaker slots: names filled in from the dashboard as they are confirmed.
SPEAKER_SLOTS = [
    ('Chairman of the Occasion', 'chairman', 'To be announced', '', None, 0),
    ('Keynote Speaker', 'keynote', 'To be announced',
     'The theme of the convention, introduced', 1, 1),
    ('Plenary Lecturer I', 'lecturer', 'To be announced', '', 2, 2),
    ('Plenary Lecturer II', 'lecturer', 'To be announced', '', 3, 3),
    ('Closing Lecturer', 'lecturer', 'To be announced', '', 4, 4),
    ('Technology Track Facilitator', 'facilitator', 'To be announced',
     'Hands-on technology workshop', 2, 5),
]


class Command(BaseCommand):
    help = "Seed the site with COHIC's starting content."

    def handle(self, *args, **options):
        # ── Institutions ───────────────────────────────────────────────────
        for i, name in enumerate(INSTITUTIONS):
            Institution.objects.update_or_create(
                name=name,
                defaults={'order': i + 1, 'is_other': False, 'is_active': True},
            )
        # The "Other" row is what makes the question answerable for a delegate
        # from a branch that is not on the register yet.
        Institution.objects.update_or_create(
            name='Other (please specify)',
            defaults={'order': 999, 'is_other': True, 'is_active': True},
        )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(INSTITUTIONS)} institutions + "Other"'
        ))

        # ── Area Councils ──────────────────────────────────────────────────
        for i, name in enumerate(AREA_COUNCILS):
            AreaCouncil.objects.update_or_create(
                name=name,
                defaults={'order': i + 1, 'is_other': False, 'is_active': True},
            )
        AreaCouncil.objects.update_or_create(
            name='Other (please specify)',
            defaults={'order': 999, 'is_other': True, 'is_active': True},
        )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(AREA_COUNCILS)} Area Councils + "Other"'
        ))

        # ── Session ────────────────────────────────────────────────────────
        for data in SESSIONS:
            EventSession.objects.update_or_create(slug=data['slug'], defaults=data)
        self.stdout.write(self.style.SUCCESS(f'✓ {len(SESSIONS)} session'))

        for data in PROGRAMMES:
            Programme.objects.update_or_create(title=data['title'], defaults=data)
        self.stdout.write(self.style.SUCCESS(f'✓ {len(PROGRAMMES)} programmes'))

        # Ordering is per-day, so the counter restarts on each new day.
        per_day = {}
        for day, time_label, title, description in SCHEDULE:
            per_day[day] = per_day.get(day, 0) + 1
            ScheduleItem.objects.update_or_create(
                day=day, title=title,
                defaults={
                    'time_label': time_label,
                    'description': description,
                    'order': per_day[day],
                },
            )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(SCHEDULE)} schedule items across 4 days'
        ))

        for i, (question, answer) in enumerate(FAQS):
            FAQ.objects.update_or_create(
                question=question, defaults={'answer': answer, 'order': i}
            )
        self.stdout.write(self.style.SUCCESS(f'✓ {len(FAQS)} FAQs'))

        for i, (name, role, quote) in enumerate(TESTIMONIALS):
            Testimonial.objects.update_or_create(
                name=name, defaults={'role': role, 'quote': quote, 'order': i}
            )
        self.stdout.write(self.style.SUCCESS(f'✓ {len(TESTIMONIALS)} testimonials'))

        now = timezone.now()
        for i, (title, category, excerpt, body) in enumerate(POSTS):
            Post.objects.update_or_create(
                title=title,
                defaults={
                    'category': category,
                    'excerpt': excerpt,
                    'body': body,
                    'is_editors_pick': i == 0,
                    'published_at': now - timezone.timedelta(days=i * 9),
                },
            )
        self.stdout.write(self.style.SUCCESS(f'✓ {len(POSTS)} posts'))

        for name, year, description, order in GALLERY_ALBUMS:
            GalleryAlbum.objects.update_or_create(
                name=name,
                defaults={'year': year, 'description': description, 'order': order},
            )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(GALLERY_ALBUMS)} gallery albums (no photos yet)'
        ))

        for name, role, title, topic, day, order in SPEAKER_SLOTS:
            Speaker.objects.update_or_create(
                name=name,
                defaults={
                    'role': role, 'title': title, 'topic': topic,
                    'day': day, 'order': order, 'is_published': False,
                },
            )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(SPEAKER_SLOTS)} speaker slots (unpublished; add names and '
            f'topics from the dashboard)'
        ))

        self.stdout.write(self.style.SUCCESS('\nSeeding complete.'))

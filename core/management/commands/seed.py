"""Populate the site with UaRC 2026's starting content.

Idempotent, safe to run more than once.

    python manage.py seed

The institution, Area Council, and Central Branch lists are the Unit's own
registers, and they are what the registration dropdowns are built from, so this
command is required before anyone can register.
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
from registration.models import (
    AreaCouncil,
    CentralBranch,
    EventSession,
    Institution,
)

# ── A. Higher-institution branches ─────────────────────────────────────────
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
    'Murthadha College of Education (MURICOED), Olodo Ibadan',
    'The Oke-Ogun Polytechnic, Saki',
    'Best Legacy College of Education, Ogbomoso',
    'Adeseun Ogundoyin Polytechnic, Eruwa',
    'Ladoke Akintola University of Technology (LAUTECH)',
    'Federal College of Forestry, Ibadan',
    'St. Winifred Inn. Institute, Ibadan',
    'College of Agriculture, Igboora',
    'Dawah Institute, Ibadan',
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

# ── B. Central Branches ────────────────────────────────────────────────────
# Bare names only: the model adds "Central Branch" to every display.
CENTRAL_BRANCHES = [
    'Saki',
    'Aperin Elekuro',
    'Eruwa',
    'Ibadan',
    'Igboho/Orelope',
    'Kishi',
    'Ogbomoso',
    'Okeho',
    'Oluyole',
    'Agbowo',
    'Apata',
    'Sango',
    'Iseyin',
    'Oyo',
    'Owode/Idi-Ope',
    'Agunpopo',
    'Oko',
    'Igbeti/Olorunsogo',
    'Igboora',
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
        'slug': 'uarc-2026-conference',
        'name': 'UaRC & Business Summit 2026',
        'starts_at_label': 'Arrival from 4:00 PM, Friday 11th December',
        'venue': 'Lead City Conference Centre, Lead City University, Ibadan',
        'order': 1,
        'description': (
            'Three-day residential conference (Friday evening to Sunday morning) '
            'bringing together Higher Institutions, Area Councils, and Central '
            'Branches for reportorial accountability, leadership deliberations, and '
            'the IDEATE • BUILD • SCALE Business Summit. Attendance is free.'
        ),
    },
]

PROGRAMMES = [
    {
        'title': 'Unit Annual Reportorial Conference (UaRC)',
        'category': 'convention',
        'is_flagship': True,
        'order': 0,
        'tagline': 'Closing the administrative year with transparency, accountability '
                   'and strategic direction across all strata of the Unit.',
        'impact': 'Higher Institutions, Area Councils & Central Branches across Oyo State',
        'description': (
            'The Reportorial Conference is the annual gathering at which the Muslim '
            "Students' Society of Nigeria (MSSN), Oyo State Area Unit, formally "
            'closes its administrative year.\n\n'
            'The Secretariat presents its administrative report, the Directorate of '
            'Secondary Schools Coordination (DSSC) reports on its activities, and '
            'the Auditors present the financial report, followed by deliberations on '
            'the theme: "Leadership: A Trust, Not a Prize".'
        ),
    },
    {
        'title': 'Business Summit: IDEATE • BUILD • SCALE',
        'category': 'leadership',
        'order': 1,
        'tagline': 'From Ideas to Opportunities, Funding, Growth & Global Markets.',
        'description': (
            'Held alongside the 2026 Reportorial Conference to prepare members for '
            'economic self-reliance. Sessions cover Ideate ("From Idea to Impact"), '
            'Build ("From Business Idea to Market-Ready Enterprise"), Agribusiness & '
            'Value Creation, Entrepreneurial Spotlight, a Practical Business Clinic, '
            'Scale ("Funding, Growth & Access to Global Markets"), and an exhibition '
            "of members' products and services."
        ),
    },
    {
        'title': "Da'wah & Tarbiyyah Programme",
        'category': 'dawah',
        'order': 2,
        'tagline': "Weekly ta'aleem, halaqah and campus outreach across Oyo State.",
        'description': (
            "The continuous spiritual work of the Unit: study circles, weekly "
            "ta'aleem, Qur'anic and Arabic classes, Tahajjud, adhkar, and outreach "
            'across campuses, Area Councils, and Central Branches.\n\n'
            'Coordinated centrally by the Unit and delivered across Oyo State.'
        ),
    },
    {
        'title': 'Students Welfare & Support Scheme',
        'category': 'welfare',
        'order': 3,
        'tagline': 'Supporting members in genuine need and strengthening welfare across strata.',
        'description': (
            'Support for members facing hardship: assistance towards fees and '
            'materials, conference feeding and accommodation arrangements, medical '
            'support, and help for students far from home.\n\n'
            'Funded by member contributions and donations from patrons, elders, '
            'alumni and friends of the Society.'
        ),
    },
    {
        'title': 'Leadership Training Programme',
        'category': 'leadership',
        'order': 4,
        'tagline': 'Preparing branch and council Umara and executives for stewardship.',
        'description': (
            'Training for incoming Higher Institution, Area Council, and Central '
            'Branch executives: administration, record keeping, finance, event '
            'management and public speaking.\n\n'
            'Every executive turns over annually, so preparing leaders for '
            'amanah (trust) keeps institutional memory alive.'
        ),
    },
    {
        'title': 'Academic Support & Career Guidance',
        'category': 'academic',
        'order': 5,
        'tagline': 'Tutorials, past-question banks, and career mentoring.',
        'description': (
            'Peer tutorials, shared study materials and past-question banks '
            'organised through the branches, plus career and entrepreneurship '
            'sessions with professionals and alumni working in the field.'
        ),
    },
]

# ── The three days (from the official conference proposal) ─────────────────
# (day, time, title, description, venue)
SCHEDULE = [
    # Day 1: Friday, 11th December 2026
    (1, '4:00 – 6:30 PM', 'Arrival, Registration & Accommodation Allocation',
     'Delegates arrive, scan QR tickets at the gate, and receive accommodation allocations. Coordinated by the Welfare & Accommodation Committees.', ''),
    (1, '6:30 – 7:00 PM', 'Salatul Maghrib', '', ''),
    (1, '7:00 – 7:20 PM', "Amir's Address",
     'Opening address by the Amir, MSSN Oyo State Area Unit.', ''),
    (1, '7:20 – 8:20 PM', 'Report of the Directorate of Secondary Schools Coordination (DSSC) & Interlude',
     'Presented by Mallam Abdulsemiu Fasasi.', ''),
    (1, '8:20 – 9:00 PM', 'First Lecture: "Unity in Diversity: The Paths and Effects"',
     "Delivered by Shaykh AbdulRahman Muh'Awwal Olalekan.", ''),
    (1, '9:00 – 9:45 PM', 'Salatul Isha & Dinner', '', ''),
    (1, '9:45 – 10:45 PM', 'Night Moment',
     'With Alh. Oriyomi Hamzat, Accord Gubernatorial Candidate (Oyo State 2027 Elections).', ''),
    (1, '10:45 PM', 'Lights Out', '', ''),

    # Day 2: Saturday, 12th December 2026
    (2, '4:45 – 5:20 AM', 'Tahajjud', '', ''),
    (2, '5:40 – 6:00 AM', 'Salatul Subh & Adhkar', '', ''),
    (2, '6:00 – 6:40 AM', 'Post-Fajr Talk: "Muslims of Yesterday and Today: The Distinction"',
     'Delivered by Ustadh Luqman Kharashi.', ''),
    (2, '6:40 – 7:30 AM', 'Secretariat Report & Reactions',
     'Administrative report presented by the Secretariat.', ''),
    (2, '7:30 – 8:00 AM', 'Personal & General Hygiene', '', ''),
    (2, '8:00 – 8:40 AM', 'General Discussion: "Vacuums and Relationships Between the Strata of MSSN OYAU"',
     'Open floor (moderated).', ''),
    (2, '8:40 – 9:20 AM', 'Breakfast', '', ''),
    (2, '9:20 – 9:50 AM', "Auditors' & Financial Report & Reactions",
     'Presented by the Auditors / Finance Department.', ''),
    (2, '9:50 – 10:00 AM', 'Arrival & Seating of Guests',
     'Coordinated by the Protocol Committee.', ''),
    (2, '10:00 – 11:00 AM', 'Formal Opening & Keynote Lecture: "Leadership: A Trust, Not a Prize"',
     'Keynote Lecture on the conference theme.', ''),
    (2, '11:00 – 11:15 AM', 'Questions & Answers',
     'Interactive session with the Keynote Lecturer.', ''),
    (2, '11:15 AM – 12:15 PM', 'Business Summit Session 1 – IDEATE: "From Idea to Impact: Turning Problems into Profitable Opportunities"',
     'Facilitated by Alh. Nurain Zakariyah. Exhibition of members\' products and services runs alongside.', ''),
    (2, '12:15 – 1:15 PM', 'Business Summit Session 2 – BUILD: "From Business Idea to Market-Ready Enterprise"',
     'Facilitated by Malik Asamu.', ''),
    (2, '1:20 – 1:45 PM', 'Salatul Dhuhr', '', ''),
    (2, '1:45 – 2:30 PM', 'Lunch', '', ''),
    (2, '2:30 – 3:20 PM', 'Business Summit Session 3 – Master Lecture, Agribusiness & Value Creation',
     '"Turning Agriculture into a Profitable Enterprise".', ''),
    (2, '3:20 – 4:00 PM', 'Entrepreneurial Spotlight: Real Stories, Real Lessons',
     'Successful entrepreneurs share their journeys.', ''),
    (2, '4:00 – 4:30 PM', 'Salatul Asr & Break', '', ''),
    (2, '4:30 – 6:00 PM', 'Cocktail with the Seriki Adini of Yorubaland, Edo & Delta',
     'Special session with Alhaji AbdulRasheed Olawoore (Omo Oku-Orun).', ''),
    (2, '6:00 – 6:30 PM', 'Rest & Preparation for Maghrib', '', ''),
    (2, '6:30 – 7:00 PM', 'Salatul Maghrib', '', ''),
    (2, '7:00 – 8:30 PM', 'Practical Business Clinic: "What Should I Do Next?"',
     'Small-group growth framework facilitated by Summit resource persons.', ''),
    (2, '8:30 – 9:00 PM', 'Salatul Isha & Dinner', '', ''),
    (2, '9:00 – 10:00 PM', 'Night Moment',
     'With Senator Sharafadeen Abiodun Alli, APC Gubernatorial Candidate (Oyo State 2027 Elections).', ''),
    (2, '10:00 PM', 'Lights Out', '', ''),

    # Day 3: Sunday, 13th December 2026
    (3, '4:45 – 5:20 AM', 'Tahajjud', '', ''),
    (3, '5:40 – 6:00 AM', 'Salatul Subh & Adhkar', '', ''),
    (3, '6:00 – 7:00 AM', 'Post-Fajr Talk: Words of Admonition',
     'With Engr. Muftau Salau (Open Salawu), APM Deputy Gubernatorial Candidate (Oyo State).', ''),
    (3, '7:00 – 7:40 AM', 'Personal Hygiene & Tidying of Accommodation', '', ''),
    (3, '7:40 – 8:20 AM', 'Breakfast', '', ''),
    (3, '8:20 – 9:20 AM', 'Business Summit Session 4 – SCALE: "Funding, Growth & Access to Global Markets"',
     'Final Business Summit session.', ''),
    (3, '9:20 – 10:00 AM', "Adoption of Communiqué, Vote of Thanks & Closing Du'a",
     'Coordinated by the Secretariat and the Amir.', ''),
    (3, '10:00 AM', 'Departure', '', ''),
]

FAQS = [
    ('How much is the conference registration fee?',
     'Registration is completely free for delegates from Higher Institutions, '
     'Area Councils, and Central Branches. There is no fee to pay online or at '
     'the gate.'),
    ('What does the Conference Committee provide for delegates?',
     'The Conference Committee is making adequate arrangements for delegates\' '
     'feeding, accommodation and souvenirs throughout the three-day residential '
     'conference.'),
    ('Who is expected to attend?',
     'All Area Council, Higher Institution, and Central Branch Umara — '
     'Amirs, Ameerahs, Secretaries and PROs of all Branches and Area Councils, '
     'leaders and past leaders of MSSN, and other members of the Society.'),
    ('How do I register and get my ticket?',
     'Complete the free registration form on this website. First pick your '
     'category (Higher Institution, Area Council, or Central Branch), then choose '
     'your branch from the dropdown. Your confirmed QR ticket is issued '
     'immediately and emailed to you.'),
    ('My institution, Area Council, or Central Branch is not listed. What do I do?',
     'Select your category first, then choose "Other (please specify)" at the '
     'bottom of the dropdown and type the name in the box that appears.'),
    ('What is the Business Summit?',
     'Running alongside the Reportorial Conference is the IDEATE • BUILD • SCALE '
     'Business Summit, featuring sessions on turning ideas into profitable halal '
     'enterprises, agribusiness, funding and scaling, a Practical Business Clinic, '
     'and an exhibition of members\' products and services.'),
    ('Is it a residential conference?',
     'Yes. It runs from Friday evening (4:00 PM, 11th December) to Sunday morning '
     '(10:00 AM, 13th December 2026) at Lead City Conference Centre, Lead City '
     'University, Ibadan. Delegates stay on site.'),
    ('How does the QR ticket work at the gate?',
     'Your ticket carries a unique QR code with an RC- reference number. Present '
     'it printed or on your phone on arrival so the accreditation team can check '
     'you in once.'),
    ('How can I sponsor, advertise in the brochure, or book an exhibition stand?',
     'We welcome sponsors, donors, Adopt-a-Meal supporters, brochure adverts, and '
     'Muslim-owned business exhibitors. Visit the Donate & Sponsor page or contact '
     'us for partnership details.'),
]

TESTIMONIALS = [
    ('Secretariat & Accountability', 'MSSN Oyo State Area Unit',
     'The Reportorial Conference is where the Unit closes its administrative year '
     'in the open: Secretariat, DSSC and Auditors render account together so every '
     'branch and council moves forward with clarity.'),
    ('Business Summit: IDEATE • BUILD • SCALE', 'Entrepreneurship & Self-Reliance',
     'Many of our members leave school into a difficult job market. The Summit '
     'helps members turn real problems around them into viable, halal enterprises '
     'with a concrete 90-day next-step plan.'),
    ('Bridging Every Stratum', 'Higher Institutions • Area Councils • Central Branches',
     'Bringing Amirs, Ameerahs, Secretaries, PROs, past leaders and members under '
     'one roof closes the gaps between campuses, Area Councils and Central Branches.'),
]

POSTS = [
    ('2026 Unit Annual Reportorial Conference & Business Summit at Lead City University',
     'Announcement',
     'The MSSN Oyo State Area Unit Annual Reportorial Conference & Business Summit '
     'holds from Friday 11th to Sunday 13th December 2026 at Lead City Conference Centre.',
     "The Muslim Students' Society of Nigeria (MSSN), Oyo State Area Unit, invites "
     'all Area Council, Higher Institution and Central Branch Umara, Amirs, '
     'Ameerahs, Secretaries, PROs, past leaders and members to the 2026 Annual '
     'Reportorial Conference & Business Summit.\n\n'
     'Holding from Friday 11th to Sunday 13th December 2026 at the Lead City '
     'Conference Centre, Lead City University, Ibadan, this year\'s theme is '
     '"Leadership: A Trust, Not a Prize".\n\n'
     'Attendance is free for all Higher Institutions, Area Councils and Central '
     'Branches, with adequate arrangements made for feeding, accommodation and '
     'souvenirs throughout the three days.'),

    ('Free Online Registration Now Open with Instant QR Tickets', 'Announcement',
     'Delegates across Higher Institutions, Area Councils and Central Branches can '
     'now register online for free and receive their QR ticket immediately.',
     'Registration for the 2026 Annual Reportorial Conference & Business Summit is '
     'now open and completely free.\n\n'
     'On the registration page, pick your category (Higher Institution, Area '
     'Council, or Central Branch), select your branch or specify "Other", and '
     'submit your details. Your confirmed QR ticket (with an RC- reference) is '
     'generated immediately and emailed to you.\n\n'
     'Present your QR ticket—printed or on your phone—at the Lead City Conference '
     'Centre gate on Friday 11th December from 4:00 PM.'),

    ('Business Summit: IDEATE • BUILD • SCALE & Exhibition', 'Business Summit',
     'Equipping MSSN members with practical entrepreneurial skills from idea '
     'generation to funding, growth and global markets.',
     'Alongside the formal presentation and adoption of the Secretariat, DSSC '
     'and Auditors\' reports, the 2026 conference features the IDEATE • BUILD • '
     'SCALE Business Summit.\n\n'
     'The Summit covers Ideate ("From Idea to Impact"), Build ("From Business Idea '
     'to Market-Ready Enterprise"), Agribusiness & Value Creation, Entrepreneurial '
     'Spotlight, a Practical Business Clinic ("What Should I Do Next?"), and Scale '
     '("Funding, Growth & Access to Global Markets").\n\n'
     'An exhibition of members\' products and services runs alongside on Saturday '
     '12th December.'),
]

GALLERY_ALBUMS = [
    ('UaRC 2026', 2026, 'Photographs from the 2026 Reportorial Conference & Business Summit.', 0),
    ('Previous Conferences', 2025, 'Unit conferences and gatherings in earlier years.', 1),
    ('Unit Programmes', None,
     "Da'wah, welfare, business and leadership programmes through the year.", 2),
]

# Speakers from Proposal 1: named speakers published; TBA slots kept unpublished
# until confirmed in the dashboard.
SPEAKER_SLOTS = [
    ('Amir, MSSN Oyo State Area Unit', 'amir',
     'Oyo State Area Unit', "Amir's Address", 1, 1, True),
    ('Mallam Abdulsemiu Fasasi', 'lecturer',
     'DSSC', 'Report of the Directorate of Secondary Schools Coordination (DSSC)', 1, 2, True),
    ("Shaykh AbdulRahman Muh'Awwal Olalekan", 'lecturer',
     'Guest Lecturer', 'Unity in Diversity: The Paths and Effects', 1, 3, True),
    ('Alh. Oriyomi Hamzat', 'guest',
     'Accord Gubernatorial Candidate, Oyo State 2027 Elections', 'Night Moment', 1, 4, True),
    ('Ustadh Luqman Kharashi', 'lecturer',
     'Post-Fajr Speaker', 'Muslims of Yesterday and Today: The Distinction', 2, 5, True),
    ('Alh. Nurain Zakariyah', 'facilitator',
     'Business Summit Facilitator',
     'Session 1 – IDEATE: From Idea to Impact: Turning Problems into Profitable Opportunities', 2, 6, True),
    ('Malik Asamu', 'facilitator',
     'Business Summit Facilitator',
     'Session 2 – BUILD: From Business Idea to Market-Ready Enterprise', 2, 7, True),
    ('Alhaji AbdulRasheed Olawoore (Omo Oku-Orun)', 'guest',
     'Seriki Adini of Yorubaland, Edo & Delta',
     'Cocktail with the Seriki Adini of Yorubaland, Edo & Delta', 2, 8, True),
    ('Senator Sharafadeen Abiodun Alli', 'guest',
     'APC Gubernatorial Candidate, Oyo State 2027 Elections', 'Night Moment', 2, 9, True),
    ('Engr. Muftau Salau (Open Salawu)', 'guest',
     'APM Deputy Gubernatorial Candidate, Oyo State', 'Post-Fajr Talk: Words of Admonition', 3, 10, True),
    ('Keynote Lecturer (To be confirmed)', 'keynote',
     'Dr. Nurudeen Asunugie / Mallam Sheu Uthman, Former National Amir',
     'Leadership: A Trust, Not a Prize', 2, 11, False),
    ('Agribusiness Master Lecturer (To be confirmed)', 'facilitator',
     'Business Summit Resource Person',
     'Session 3 – Turning Agriculture into a Profitable Enterprise', 2, 12, False),
    ('Session 4 Speaker (To be confirmed)', 'facilitator',
     'Business Summit Resource Person',
     'Session 4 – SCALE: Funding, Growth & Access to Global Markets', 3, 13, False),
]


class Command(BaseCommand):
    help = "Seed the site with UaRC 2026's starting content."

    def handle(self, *args, **options):
        # ── Institutions ───────────────────────────────────────────────────
        for i, name in enumerate(INSTITUTIONS):
            Institution.objects.update_or_create(
                name=name,
                defaults={'order': i + 1, 'is_other': False, 'is_active': True},
            )
        Institution.objects.update_or_create(
            name='Other (please specify)',
            defaults={'order': 999, 'is_other': True, 'is_active': True},
        )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(INSTITUTIONS)} institutions + "Other"'
        ))

        # ── Central Branches ───────────────────────────────────────────────
        for i, name in enumerate(CENTRAL_BRANCHES):
            CentralBranch.objects.update_or_create(
                name=name,
                defaults={'order': i + 1, 'is_other': False, 'is_active': True},
            )
        CentralBranch.objects.update_or_create(
            name='Other (please specify)',
            defaults={'order': 999, 'is_other': True, 'is_active': True},
        )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(CENTRAL_BRANCHES)} Central Branches + "Other"'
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

        # ── Schedule ───────────────────────────────────────────────────────
        per_day = {}
        for day, time_label, title, description, venue in SCHEDULE:
            per_day[day] = per_day.get(day, 0) + 1
            ScheduleItem.objects.update_or_create(
                day=day, title=title,
                defaults={
                    'time_label': time_label,
                    'description': description,
                    'venue': venue,
                    'order': per_day[day],
                },
            )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(SCHEDULE)} schedule items across 3 days'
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
                    'published_at': now - timezone.timedelta(days=i * 3),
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

        for name, role, title, topic, day, order, published in SPEAKER_SLOTS:
            Speaker.objects.update_or_create(
                name=name,
                defaults={
                    'role': role, 'title': title, 'topic': topic,
                    'day': day, 'order': order, 'is_published': published,
                },
            )
        self.stdout.write(self.style.SUCCESS(
            f'✓ {len(SPEAKER_SLOTS)} speakers seeded'
        ))

        self.stdout.write(self.style.SUCCESS('\nSeeding complete.'))

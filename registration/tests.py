"""End-to-end cover for the flow the whole site exists to run.

The registration → pending → verify → confirmed → check-in path touches models,
forms, views, emails and the dashboard, so it is the one thing that must not be
allowed to break silently.
"""

import io

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from core.models import ScheduleItem
from registration.models import AreaCouncil, EventSession, Institution, Registration


def fake_receipt(name='receipt.png'):
    """A real (tiny) PNG, because the field is an ImageField and Pillow checks."""
    buffer = io.BytesIO()
    Image.new('RGB', (24, 24), (255, 255, 255)).save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


class RegistrationFlowTests(TestCase):
    def setUp(self):
        self.session = EventSession.objects.create(
            name='COHIC 2026 Full Camp', slug='camp', capacity=100
        )
        self.institution = Institution.objects.create(name='University of Ibadan')
        self.other_institution = Institution.objects.create(
            name='Other (please specify)', is_other=True, order=999
        )
        self.council = AreaCouncil.objects.create(name='Eleyele')
        self.other_council = AreaCouncil.objects.create(
            name='Other (please specify)', is_other=True, order=999
        )

    def payload(self, **overrides):
        data = {
            'full_name': 'Aisha Bello',
            'email': 'Aisha@Example.COM',
            'phone': '+234 800 000 0000',
            'gender': 'sister',
            'institution': self.institution.pk,
            'area_council': self.council.pk,
            'department': 'Computer Science',
            'level': '300 Level',
            'medical_notes': '',
            'payment_reference': 'TRX-99887766',
            'receipt': fake_receipt(),
        }
        data.update(overrides)
        return data

    # ── Registering ────────────────────────────────────────────────────────

    def test_registering_creates_a_pending_delegate_and_emails_them(self):
        response = self.client.post(reverse('registration:register'), self.payload())

        reg = Registration.objects.get()
        self.assertRedirects(response, reg.get_absolute_url())

        self.assertEqual(reg.status, 'pending')
        self.assertTrue(reg.reference.startswith('COH-'))
        self.assertEqual(reg.email, 'aisha@example.com')   # normalised
        self.assertEqual(reg.session, self.session)        # single session auto-filled
        self.assertEqual(reg.amount_paid, 3000)
        self.assertTrue(reg.receipt)
        self.assertTrue(reg.qr_code)

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Registration received', mail.outbox[0].subject)
        self.assertIn(reg.reference, mail.outbox[0].subject)
        self.assertTrue(reg.email_sent)
        self.assertFalse(reg.confirmation_sent)

    def test_a_receipt_is_required(self):
        data = self.payload()
        data.pop('receipt')
        self.client.post(reverse('registration:register'), data)
        self.assertEqual(Registration.objects.count(), 0)

    def test_institution_and_council_are_required(self):
        for field in ('institution', 'area_council'):
            data = self.payload()
            data.pop(field)
            self.client.post(reverse('registration:register'), data)
            self.assertEqual(Registration.objects.count(), 0, field)

    def test_choosing_other_requires_the_delegate_to_name_it(self):
        response = self.client.post(reverse('registration:register'), self.payload(
            institution=self.other_institution.pk,
        ))
        self.assertEqual(Registration.objects.count(), 0)
        self.assertContains(response, 'Please type the name of your institution')

        self.client.post(reverse('registration:register'), self.payload(
            institution=self.other_institution.pk,
            institution_other='Some New Polytechnic',
        ))
        reg = Registration.objects.get()
        self.assertEqual(reg.institution_name, 'Some New Polytechnic')

    def test_other_council_reads_back_with_its_suffix(self):
        self.client.post(reverse('registration:register'), self.payload(
            area_council=self.other_council.pk,
            area_council_other='Bodija',
        ))
        self.assertEqual(Registration.objects.get().area_council_name,
                         'Bodija Area Council')

    def test_named_council_reads_back_with_its_suffix(self):
        self.client.post(reverse('registration:register'), self.payload())
        self.assertEqual(Registration.objects.get().area_council_name,
                         'Eleyele Area Council')

    def test_the_same_email_cannot_register_twice(self):
        self.client.post(reverse('registration:register'), self.payload())
        self.client.post(reverse('registration:register'), self.payload())
        self.assertEqual(Registration.objects.count(), 1)

    def test_a_full_camp_turns_registration_away(self):
        self.session.capacity = 0
        self.session.save()
        self.client.post(reverse('registration:register'), self.payload())
        self.assertEqual(Registration.objects.count(), 0)

    # ── The ticket ─────────────────────────────────────────────────────────

    def test_pending_ticket_is_stamped_and_carries_the_meal_card(self):
        self.client.post(reverse('registration:register'), self.payload())
        reg = Registration.objects.get()

        response = self.client.get(reg.get_absolute_url())
        self.assertContains(response, 'Pending')
        self.assertContains(response, 'Meal Ticket')
        # Four camp days by three services.
        for label in ('Day 1', 'Day 2', 'Day 3', 'Day 4'):
            self.assertContains(response, label)
        for period in ('Morning', 'Afternoon', 'Night'):
            self.assertContains(response, period)

    def test_confirmed_ticket_says_so(self):
        self.client.post(reverse('registration:register'), self.payload())
        reg = Registration.objects.get()
        reg.verify()
        self.assertContains(self.client.get(reg.get_absolute_url()), 'confirmed')


class VerificationTests(TestCase):
    def setUp(self):
        self.session = EventSession.objects.create(
            name='Camp', slug='camp', capacity=100
        )
        self.institution = Institution.objects.create(name='University of Ibadan')
        self.council = AreaCouncil.objects.create(name='Eleyele')
        self.staff = User.objects.create_user(
            'organiser', password='not-a-real-password', is_staff=True
        )
        self.reg = Registration.objects.create(
            full_name='Aisha Bello', email='aisha@example.com', phone='0800',
            gender='sister', institution=self.institution, area_council=self.council,
            session=self.session, receipt=fake_receipt(), amount_paid=3000,
        )

    def test_the_queue_needs_a_staff_login(self):
        response = self.client.get(reverse('dashboard:verify'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('dashboard:login'), response['Location'])

    def test_confirming_verifies_records_who_and_emails_the_ticket(self):
        self.client.force_login(self.staff)
        self.client.post(
            reverse('dashboard:registration_detail', args=[self.reg.pk]),
            {'action': 'confirm'},
        )
        self.reg.refresh_from_db()

        self.assertEqual(self.reg.status, 'confirmed')
        self.assertTrue(self.reg.is_verified)
        self.assertIsNotNone(self.reg.verified_at)
        self.assertEqual(self.reg.verified_by, self.staff)
        self.assertTrue(self.reg.confirmation_sent)

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('confirmed', mail.outbox[0].subject)

    def test_rejecting_tells_the_delegate_why(self):
        self.client.force_login(self.staff)
        self.client.post(
            reverse('dashboard:registration_detail', args=[self.reg.pk]),
            {'action': 'reject', 'review_note': 'The receipt shows the wrong amount.'},
        )
        self.reg.refresh_from_db()

        self.assertEqual(self.reg.status, 'rejected')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('The receipt shows the wrong amount.', mail.outbox[0].body)

    def test_bulk_confirm_clears_the_queue(self):
        second = Registration.objects.create(
            full_name='Yusuf Adeleke', email='yusuf@example.com', phone='0801',
            gender='brother', institution=self.institution, area_council=self.council,
            session=self.session, receipt=fake_receipt(), amount_paid=3000,
        )
        self.client.force_login(self.staff)
        self.client.post(reverse('dashboard:bulk_confirm'),
                         {'pk': [self.reg.pk, second.pk]})

        self.assertEqual(Registration.objects.filter(status='confirmed').count(), 2)
        self.assertEqual(len(mail.outbox), 2)

    # ── The gate ───────────────────────────────────────────────────────────

    def test_a_pending_delegate_is_not_admitted(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('dashboard:check_in_station'), {'pk': self.reg.pk})
        self.reg.refresh_from_db()
        self.assertEqual(self.reg.status, 'pending')

    def test_a_confirmed_delegate_is_admitted(self):
        self.reg.verify()
        self.client.force_login(self.staff)
        self.client.post(reverse('dashboard:check_in_station'), {'pk': self.reg.pk})
        self.reg.refresh_from_db()
        self.assertEqual(self.reg.status, 'checked_in')
        self.assertIsNotNone(self.reg.checked_in_at)

    def test_scanning_a_pending_ticket_refuses_it(self):
        self.client.force_login(self.staff)
        response = self.client.get(
            reverse('registration:check_in', args=[self.reg.ticket_uid])
        )
        self.assertContains(response, 'Do not admit yet')
        self.reg.refresh_from_db()
        self.assertEqual(self.reg.status, 'pending')

    def test_pending_delegates_still_hold_their_place(self):
        # They have paid; counting only verified ones would oversell the camp.
        self.assertEqual(self.session.confirmed_count, 1)
        self.assertEqual(self.session.verified_count, 0)


class PublicPageTests(TestCase):
    """Every public URL renders. Catches a template typo before a delegate does."""

    def setUp(self):
        EventSession.objects.create(name='Camp', slug='camp', capacity=100)
        Institution.objects.create(name='University of Ibadan')
        AreaCouncil.objects.create(name='Eleyele')

    def test_every_page_renders(self):
        for name in ('core:home', 'core:about', 'core:unit', 'core:programmes',
                     'core:events', 'core:gallery', 'core:blog', 'core:donate',
                     'core:faq', 'core:contact', 'registration:register'):
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_the_schedule_groups_into_four_days(self):
        ScheduleItem.objects.create(day=1, time_label='10:00 AM', title='Arrival')
        ScheduleItem.objects.create(day=4, time_label='1:00 PM', title='Departure')

        response = self.client.get(reverse('core:events'))
        self.assertContains(response, 'Arrival')
        self.assertContains(response, 'Departure')
        self.assertContains(response, 'id="day-1"')
        self.assertContains(response, 'id="day-4"')

    def test_the_account_details_are_on_the_registration_page(self):
        response = self.client.get(reverse('registration:register'))
        self.assertContains(response, '0004152778')
        self.assertContains(response, 'MSSN OYO AREA UNIT')
        self.assertContains(response, 'Jaiz Bank')


class DashboardPageTests(TestCase):
    """The organiser screens render for staff and are closed to everyone else."""

    def setUp(self):
        EventSession.objects.create(name='Camp', slug='camp', capacity=100)
        self.staff = User.objects.create_user(
            'organiser', password='not-a-real-password', is_staff=True
        )

    def test_staff_can_open_every_dashboard_screen(self):
        self.client.force_login(self.staff)
        for name in ('dashboard:overview', 'dashboard:verify',
                     'dashboard:registrations', 'dashboard:check_in_station',
                     'dashboard:messages', 'dashboard:subscribers',
                     'dashboard:gallery_upload'):
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_every_content_type_lists_and_offers_a_form(self):
        from dashboard.registry import CONTENT

        self.client.force_login(self.staff)
        for slug in CONTENT:
            with self.subTest(slug=slug):
                self.assertEqual(
                    self.client.get(
                        reverse('dashboard:content_list', args=[slug])
                    ).status_code, 200)
                self.assertEqual(
                    self.client.get(
                        reverse('dashboard:content_create', args=[slug])
                    ).status_code, 200)

    def test_a_non_staff_user_is_turned_away(self):
        User.objects.create_user('member', password='not-a-real-password')
        self.client.login(username='member', password='not-a-real-password')
        response = self.client.get(reverse('dashboard:overview'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('dashboard:login'), response['Location'])

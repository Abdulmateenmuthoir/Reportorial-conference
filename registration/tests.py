"""End-to-end tests for UaRC 2026 registration, ticketing, check-in, and dashboard."""

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from core.models import ScheduleItem
from registration.models import (
    AreaCouncil,
    CentralBranch,
    EventSession,
    Institution,
    Registration,
)


class RegistrationFlowTests(TestCase):
    def setUp(self):
        self.session = EventSession.objects.create(
            name='UaRC & Business Summit 2026', slug='uarc-2026-conference'
        )
        self.institution = Institution.objects.create(name='University of Ibadan')
        self.other_institution = Institution.objects.create(
            name='Other (please specify)', is_other=True, order=999
        )
        self.council = AreaCouncil.objects.create(name='Eleyele')
        self.other_council = AreaCouncil.objects.create(
            name='Other (please specify)', is_other=True, order=999
        )
        self.central_branch = CentralBranch.objects.create(name='Saki')
        self.other_central_branch = CentralBranch.objects.create(
            name='Other (please specify)', is_other=True, order=999
        )

    def payload(self, **overrides):
        data = {
            'full_name': 'Aisha Bello',
            'email': 'Aisha@Example.COM',
            'phone': '+234 800 000 0000',
            'gender': 'sister',
            'office': 'amir_ameerah',
            'category': 'higher_institution',
            'institution': self.institution.pk,
            'department': 'Computer Science',
            'level': '300 Level',
            'medical_notes': '',
        }
        data.update(overrides)
        return data

    def test_registering_immediately_confirms_and_emails_ticket(self):
        response = self.client.post(reverse('registration:register'), self.payload())

        reg = Registration.objects.get()
        self.assertRedirects(response, reg.get_absolute_url())

        self.assertEqual(reg.status, 'confirmed')
        self.assertTrue(reg.reference.startswith('RC-'))
        self.assertEqual(reg.email, 'aisha@example.com')
        self.assertEqual(reg.session, self.session)
        self.assertEqual(reg.branch_name, 'University of Ibadan')
        self.assertTrue(reg.qr_code)

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Your registration ticket', mail.outbox[0].subject)
        self.assertIn(reg.reference, mail.outbox[0].subject)
        self.assertNotIn('Meal Ticket', mail.outbox[0].body)
        self.assertTrue(reg.email_sent)

    def test_area_council_registration_and_suffix(self):
        self.client.post(reverse('registration:register'), self.payload(
            category='area_council',
            institution='',
            area_council=self.council.pk,
        ))
        reg = Registration.objects.get()
        self.assertEqual(reg.branch_name, 'Eleyele Area Council')
        self.assertIsNone(reg.institution)

    def test_central_branch_registration_and_suffix(self):
        self.client.post(reverse('registration:register'), self.payload(
            category='central_branch',
            institution='',
            central_branch=self.central_branch.pk,
        ))
        reg = Registration.objects.get()
        self.assertEqual(reg.branch_name, 'Saki Central Branch')
        self.assertIsNone(reg.institution)

    def test_choosing_other_requires_specifying_name_in_each_category(self):
        # Higher Institution -> Other
        response = self.client.post(reverse('registration:register'), self.payload(
            category='higher_institution',
            institution=self.other_institution.pk,
        ))
        self.assertEqual(Registration.objects.count(), 0)
        self.assertContains(response, 'Please type the name of your institution')

        # Central Branch -> Other
        self.client.post(reverse('registration:register'), self.payload(
            category='central_branch',
            institution='',
            central_branch=self.other_central_branch.pk,
            central_branch_other='Moniya',
        ))
        reg = Registration.objects.get()
        self.assertEqual(reg.branch_name, 'Moniya Central Branch')

    def test_the_same_email_cannot_register_twice(self):
        self.client.post(reverse('registration:register'), self.payload())
        self.client.post(reverse('registration:register'), self.payload())
        self.assertEqual(Registration.objects.count(), 1)

    def test_ticket_page_is_confirmed_and_has_no_meal_ticket(self):
        self.client.post(reverse('registration:register'), self.payload())
        reg = Registration.objects.get()

        response = self.client.get(reg.get_absolute_url())
        self.assertContains(response, 'Confirmed')
        self.assertContains(response, reg.reference)
        self.assertNotContains(response, 'Meal Ticket')


class CheckInTests(TestCase):
    def setUp(self):
        self.session = EventSession.objects.create(
            name='UaRC 2026', slug='uarc-2026'
        )
        self.institution = Institution.objects.create(name='University of Ibadan')
        self.staff = User.objects.create_user(
            'organiser', password='not-a-real-password', is_staff=True
        )
        self.reg = Registration.objects.create(
            full_name='Aisha Bello', email='aisha@example.com', phone='0800',
            gender='sister', category='higher_institution',
            institution=self.institution, session=self.session,
        )

    def test_check_in_station_admits_confirmed_delegate(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('dashboard:check_in_station'), {'pk': self.reg.pk})
        self.reg.refresh_from_db()
        self.assertEqual(self.reg.status, 'checked_in')
        self.assertIsNotNone(self.reg.checked_in_at)

    def test_scanning_cancelled_ticket_refuses_it(self):
        self.reg.status = 'cancelled'
        self.reg.save(update_fields=['status'])

        self.client.force_login(self.staff)
        response = self.client.get(
            reverse('registration:check_in', args=[self.reg.ticket_uid])
        )
        self.assertContains(response, 'Do not admit')
        self.reg.refresh_from_db()
        self.assertEqual(self.reg.status, 'cancelled')


class PublicPageTests(TestCase):
    def setUp(self):
        EventSession.objects.create(name='UaRC 2026', slug='uarc-2026')
        Institution.objects.create(name='University of Ibadan')
        AreaCouncil.objects.create(name='Eleyele')
        CentralBranch.objects.create(name='Saki')

    def test_every_page_renders(self):
        for name in (
            'core:home', 'core:about', 'core:unit', 'core:programmes',
            'core:events', 'core:gallery', 'core:blog', 'core:donate',
            'core:faq', 'core:contact', 'registration:register',
        ):
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_the_schedule_groups_into_two_days(self):
        ScheduleItem.objects.create(day=1, time_label='4:00 PM', title='Arrival')
        ScheduleItem.objects.create(day=2, time_label='10:00 PM', title='Lights Out / Closing')

        response = self.client.get(reverse('core:events'))
        self.assertContains(response, 'Arrival')
        self.assertContains(response, 'Lights Out / Closing')
        self.assertContains(response, 'id="day-1"')
        self.assertContains(response, 'id="day-2"')


class DashboardPageTests(TestCase):
    def setUp(self):
        EventSession.objects.create(name='UaRC 2026', slug='uarc-2026')
        self.staff = User.objects.create_user(
            'organiser', password='not-a-real-password', is_staff=True
        )

    def test_staff_can_open_every_dashboard_screen(self):
        self.client.force_login(self.staff)
        for name in (
            'dashboard:overview', 'dashboard:registrations',
            'dashboard:check_in_station', 'dashboard:messages',
            'dashboard:subscribers', 'dashboard:gallery_upload',
        ):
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

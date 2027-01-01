"""
The three doors and the locks. An address is not a lock: every test below
types an address it should not be allowed to open.
"""
from django.contrib.auth.models import Group, User
from django.test import TestCase

from claims import workflow
from claims.models import Claim, Professor
from claims.roles import PROFESSORS

from .helpers import PASSWORD, fao, fao_example, professor, user


class Doors(TestCase):
    def setUp(self):
        self.owner = professor("owner")
        self.stranger = professor("stranger")
        self.desk = fao()
        self.claim, self.items = fao_example(self.owner)
        self.receipt = self.items["dinner"]

    def login(self, person):
        self.client.force_login(person)

    def test_anonymous_people_are_sent_to_the_login_page(self):
        for address in ["/claims/", f"/claims/{self.claim.pk}/", "/fao/", f"/receipts/{self.receipt.pk}/",
                        "/fao/export/"]:
            with self.subTest(address=address):
                response = self.client.get(address)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response["Location"].startswith("/login/"))

    def test_home_sends_each_role_to_its_door(self):
        self.login(self.owner)
        self.assertRedirects(self.client.get("/"), "/claims/")
        self.login(self.desk)
        self.assertRedirects(self.client.get("/"), "/fao/")

    def test_a_professor_cannot_open_another_professors_claim(self):
        self.login(self.stranger)
        for address in [f"/claims/{self.claim.pk}/", f"/claims/{self.claim.pk}/expenses/{self.receipt.pk}/",
                        f"/receipts/{self.receipt.pk}/", f"/claims/{self.claim.pk}/edit/"]:
            with self.subTest(address=address):
                self.assertEqual(self.client.get(address).status_code, 404)
        self.assertEqual(self.client.post(f"/claims/{self.claim.pk}/submit/").status_code, 404)
        self.assertEqual(self.client.post(f"/claims/{self.claim.pk}/delete/").status_code, 404)
        self.assertTrue(Claim.objects.filter(pk=self.claim.pk).exists())

    def test_a_professor_cannot_open_the_fao_desk(self):
        self.login(self.owner)
        for address in ["/fao/", f"/fao/claims/{self.claim.pk}/", "/fao/export/", "/fao/receipts/", "/fao/outbox/"]:
            with self.subTest(address=address):
                self.assertEqual(self.client.get(address).status_code, 403)
        self.assertEqual(self.client.get("/admin/").status_code, 302)  # not staff: sent to the admin login

    def test_a_professor_cannot_approve_through_the_fao_address(self):
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        self.login(self.owner)
        response = self.client.post(f"/fao/claims/{self.claim.pk}/move/", {"to": "approve"})
        self.assertEqual(response.status_code, 403)
        self.claim.refresh_from_db()
        self.assertEqual(self.claim.status, Claim.SUBMITTED)

    def test_the_fao_sees_every_receipt_but_has_no_professor_pages(self):
        self.login(self.desk)
        response = self.client.get(f"/receipts/{self.receipt.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.client.get("/claims/").status_code, 403)

    def test_a_submitted_claim_cannot_be_changed_by_typing_addresses(self):
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        self.login(self.owner)
        response = self.client.post(f"/claims/{self.claim.pk}/expenses/{self.receipt.pk}/delete/")
        self.assertRedirects(response, f"/claims/{self.claim.pk}/")
        self.assertTrue(self.claim.expenses.filter(pk=self.receipt.pk).exists())
        response = self.client.post(f"/claims/{self.claim.pk}/expenses/{self.receipt.pk}/",
                                    {"category": self.receipt.category_id, "date": "2025-09-02",
                                     "vendor": "Changed", "amount": "1"})
        self.receipt.refresh_from_db()
        self.assertEqual(self.receipt.vendor, "La Guinguette")


class FaoInTheAdmin(TestCase):
    def setUp(self):
        self.desk = fao()
        self.client.force_login(self.desk)

    def test_fao_members_get_the_back_office(self):
        self.assertTrue(self.desk.is_staff)
        self.desk.groups.clear()
        self.desk.refresh_from_db()
        self.assertFalse(self.desk.is_staff)

    def test_the_fao_creates_a_professor(self):
        response = self.client.post("/admin/claims/professor/add/", {
            "username": "jdoe", "first_name": "Jane", "last_name": "Doe", "email": "jane.doe@example.org",
            "password1": "Visiting-2026-ok", "password2": "Visiting-2026-ok",
            "is_superuser": "on", "is_staff": "on",  # a cheeky attempt: ignored
        })
        self.assertEqual(response.status_code, 302, response.content[:500])
        created = User.objects.get(username="jdoe")
        self.assertTrue(created.groups.filter(name=PROFESSORS).exists())
        self.assertFalse(created.is_staff)
        self.assertFalse(created.is_superuser)
        self.assertTrue(self.client.login(username="jdoe", password="Visiting-2026-ok"))

    def test_the_fao_only_sees_professors(self):
        professor("visible")
        user("boss", is_superuser=True, is_staff=True)
        names = list(Professor.objects.values_list("username", flat=True))
        response = self.client.get("/admin/claims/professor/")
        self.assertContains(response, "visible")
        self.assertNotContains(response, "boss")
        self.assertEqual(names, ["visible"])

    def test_the_fao_cannot_open_users_or_groups(self):
        self.assertEqual(self.client.get("/admin/auth/user/").status_code, 403)
        self.assertEqual(self.client.get("/admin/auth/group/").status_code, 403)
        boss = user("boss", is_superuser=True, is_staff=True)
        self.assertEqual(self.client.get(f"/admin/claims/professor/{boss.pk}/change/").status_code, 302)

    def test_the_fao_changes_a_limit(self):
        from claims.models import Envelope
        visa = Envelope.objects.get(code="visa")
        response = self.client.post(f"/admin/claims/envelope/{visa.pk}/change/", {
            "code": "visa", "name": "Visa", "invoice": "2", "cap": "75.00", "order": "7",
            "explanation": visa.explanation})
        self.assertEqual(response.status_code, 302)
        visa.refresh_from_db()
        self.assertEqual(str(visa.cap), "75.00")


class LoginPage(TestCase):
    def test_login_works_and_wrong_passwords_do_not(self):
        professor("ana")
        self.assertEqual(self.client.get("/login/").status_code, 200)
        response = self.client.post("/login/", {"username": "ana", "password": "wrong"})
        self.assertContains(response, "didn't match")
        response = self.client.post("/login/", {"username": "ana", "password": PASSWORD})
        self.assertRedirects(response, "/", fetch_redirect_response=False)

    def test_a_user_without_a_role(self):
        nobody = User.objects.create_user("nobody", password=PASSWORD)
        self.client.force_login(nobody)
        self.assertEqual(self.client.get("/").status_code, 403)
        self.assertFalse(Group.objects.filter(user=nobody).exists())

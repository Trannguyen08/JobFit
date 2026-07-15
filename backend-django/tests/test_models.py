import pytest
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.core.models import Session, JobSource

User = get_user_model()


class UserModelTest(TestCase):
    def test_create_user(self):
        user = User.objects.create_user(email="test@example.com", password="testpass123")
        self.assertEqual(user.email, "test@example.com")
        self.assertTrue(user.check_password("testpass123"))
        self.assertFalse(user.is_staff)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(email="admin@example.com", password="adminpass")
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)


class JobSourceModelTest(TestCase):
    def setUp(self):
        self.source = JobSource.objects.create(
            name="TopCV",
            base_url="https://www.topcv.vn",
            enabled=True,
            adapter_type="topcv",
        )

    def test_source_str(self):
        self.assertIn("TopCV", str(self.source))
        self.assertIn("enabled", str(self.source))


class SessionAPITest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="user@example.com", password="pass1234")

    def test_register(self):
        resp = self.client.post(
            "/api/auth/register/",
            {"email": "new@example.com", "password": "newpass123", "password_confirm": "newpass123"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertIn("tokens", resp.json())

    def test_login(self):
        resp = self.client.post(
            "/api/auth/login/",
            {"email": "user@example.com", "password": "pass1234"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("access", resp.json()["tokens"])

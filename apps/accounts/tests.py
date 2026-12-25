from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework.test import APITestCase


class AuthTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_register_login_logout_delete(self):
        data = {"username": "hari", "email": "hari@example.com", "password": "Str0ng-pass-99"}
        self.assertEqual(self.client.post("/api/auth/register/", data).status_code, 201)
        self.assertNotEqual(User.objects.get().password, data["password"])
        tokens = self.client.post("/api/auth/login/", data).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get("/api/auth/me/").data["username"], "hari")
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": tokens["refresh"]}).status_code, 204)
        again = self.client.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]})
        self.assertEqual(again.status_code, 401)
        self.assertEqual(self.client.delete("/api/auth/me/", {"password": "wrong"}).status_code, 400)
        self.assertEqual(self.client.delete("/api/auth/me/", {"password": data["password"]}).status_code, 204)

    def test_change_password(self):
        User.objects.create_user("gita", password="Str0ng-pass-99")
        old = self.client.post("/api/auth/login/", {"username": "gita", "password": "Str0ng-pass-99"}).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {old['access']}")
        new = {"old_password": "Str0ng-pass-99", "new_password": "An0ther-pass-77"}
        self.assertEqual(self.client.post("/api/auth/change-password/", new).status_code, 200)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/token/refresh/", {"refresh": old["refresh"]}).status_code, 401)

    def test_private_and_health(self):
        for url in ("/api/wallet/", "/api/portfolio/", "/api/reports/wallet/"):
            self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.get("/api/health/").status_code, 200)

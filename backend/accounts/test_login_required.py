from django.urls import get_resolver
from rest_framework import status
from rest_framework.test import APITestCase


def api_paths():
    """Every /api/ URL pattern, with any id filled in as 1."""
    paths = set()

    def walk(patterns, prefix=""):
        for pattern in patterns:
            route = prefix + str(pattern.pattern)
            if hasattr(pattern, "url_patterns"):
                walk(pattern.url_patterns, route)
                continue
            path = (
                route.replace("^", "").replace("$", "").replace("\\.(?P<format>[a-z0-9]+)/?", "")
            )
            if "(?P<format>" in path or "<format>" in path:
                continue
            for token in ("(?P<pk>[^/.]+)", "<int:pk>", "<pk>", "(?P<submission_id>[^/.]+)"):
                path = path.replace(token, "1")
            if path.startswith("api/") and "(?P" not in path and "<" not in path:
                paths.add("/" + path)

    walk(get_resolver().url_patterns)
    return sorted(paths)


class LoginRequiredTests(APITestCase):
    def test_every_api_endpoint_refuses_logged_out_users(self):
        open_on_purpose = {"/api/auth/token/", "/api/auth/token/refresh/"}
        paths = [path for path in api_paths() if path not in open_on_purpose]
        self.assertGreater(len(paths), 20)

        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path, follow=True)
                # Refused either way: 401 (no login) or 403 (batches answer 403).
                self.assertIn(
                    response.status_code,
                    (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                )

    def test_login_endpoint_stays_open(self):
        response = self.client.post(
            "/api/auth/token/", {"username": "nobody", "password": "wrong"}, format="json"
        )
        # Wrong details are refused, but the endpoint itself is reachable.
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("detail", response.data)

import os
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

import jwt
from django.conf import settings
from django.core import mail
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from access_requests.models import AccessRequest
from accounts.models import (
    EmailVerificationToken,
    PasswordResetToken,
    Permission,
    Role,
    User,
)
from accounts.services import verify_google_id_token
from audit.models import AuditLog
from servers.models import Server, ServerGroup

PERMS = {
    "server.read": "read",
    "server.create": "create",
    "server.update": "update",
    "server.delete": "delete",
    "server.restart": "restart",
    "group.read": "group read",
    "group.crud": "group crud",
    "user.read": "user read",
    "user.role": "user role",
    "user.block": "user block",
    "role.read": "role read",
    "access_request.create": "jit create",
    "access_request.approve": "jit approve",
    "audit.read": "audit read",
}
ROLE_PERMS = {
    "viewer": ["server.read", "group.read"],
    "operator": ["server.read", "group.read", "server.restart", "access_request.create"],
    "admin": list(PERMS.keys()),
}

# Faqat test uchun mo'ljallangan qiymatlar (haqiqiy demo parollar emas).
ADMIN_PW = "TestAdmin#2026"
OPERATOR_PW = "TestOperator#2026"
VIEWER_PW = "TestViewer#2026"


class BaseSetup(TestCase):
    def setUp(self):
        perms = {code: Permission.objects.create(codename=code, name=name) for code, name in PERMS.items()}
        self.roles = {}
        for slug, codes in ROLE_PERMS.items():
            role = Role.objects.create(name=slug.capitalize(), slug=slug)
            role.permissions.set([perms[c] for c in codes])
            self.roles[slug] = role

        self.alpha = ServerGroup.objects.create(name="Alpha")
        self.beta = ServerGroup.objects.create(name="Beta")

        self.admin = User.objects.create_user(
            "admin@test.local", ADMIN_PW, role=self.roles["admin"], email_verified=True
        )
        self.op_alpha = User.objects.create_user(
            "op_alpha@test.local",
            OPERATOR_PW,
            role=self.roles["operator"],
            group=self.alpha,
            email_verified=True,
        )
        self.op_beta = User.objects.create_user(
            "op_beta@test.local",
            OPERATOR_PW,
            role=self.roles["operator"],
            group=self.beta,
            email_verified=True,
        )
        self.viewer = User.objects.create_user(
            "viewer@test.local",
            VIEWER_PW,
            role=self.roles["viewer"],
            group=self.alpha,
            email_verified=True,
        )

        self.alpha_srv = Server.objects.create(name="alpha-1", ip_address="10.0.0.1", group=self.alpha)
        self.beta_srv = Server.objects.create(name="beta-1", ip_address="10.0.0.2", group=self.beta)

        self.client = APIClient()

    def login(self, email, password, client=None):
        c = client or self.client
        resp = c.post("/api/auth/login/", {"email": email, "password": password}, format="json")
        return resp


class AuthenticationTests(BaseSetup):
    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_a1_a2_register_hashes_with_argon2(self):
        resp = self.client.post(
            "/api/auth/register/",
            {"email": "new@test.local", "full_name": "New", "password": "Strong12345!"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        user = User.objects.get(email="new@test.local")
        self.assertTrue(user.password.startswith("argon2"))
        self.assertFalse(user.email_verified)
        self.assertTrue(resp.data["email_sent"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/verify-email?token=", mail.outbox[0].body)

    def test_a3_weak_password_rejected(self):
        resp = self.client.post(
            "/api/auth/register/",
            {"email": "weak@test.local", "password": "short"},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_a8_brute_force_locks_account(self):
        for _ in range(5):
            self.login(self.op_alpha.email, "WrongPass123!")
        # 6th attempt, even with correct password, must be locked
        resp = self.login(self.op_alpha.email, OPERATOR_PW)
        self.assertEqual(resp.status_code, 429)
        self.assertEqual(resp.data["code"], "account_locked")

    def test_b2_session_fixation_cycles_id(self):
        client = APIClient()
        pre = client.cookies.get("sessionid")
        resp = self.login(self.op_alpha.email, OPERATOR_PW, client=client)
        post = client.cookies.get("sessionid")
        self.assertEqual(resp.status_code, 200)
        self.assertIsNotNone(post)
        self.assertNotEqual(pre.value if pre else None, post.value)

    def test_b4_logout_invalidates_session(self):
        self.login(self.viewer.email, VIEWER_PW)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)
        self.client.post("/api/auth/logout/")
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_a8_failure_is_audited(self):
        self.login(self.viewer.email, "WrongPass123!")
        self.assertTrue(AuditLog.objects.filter(action="auth.login.failed").exists())


class EmailVerificationTests(BaseSetup):
    def _register(self, email="new@test.local", password="Strong12345!"):
        resp = self.client.post(
            "/api/auth/register/",
            {"email": email, "full_name": "New", "password": password},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        user = User.objects.get(email=email)
        body = mail.outbox[-1].body
        self.assertIn("/verify-email?token=", body)
        token = body.split("token=")[1].splitlines()[0].strip()
        return user, token

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_registration_requires_verification_before_login(self):
        user, token = self._register()
        self.assertFalse(user.email_verified)

        stored = EmailVerificationToken.objects.get(user=user)
        self.assertNotEqual(stored.token_hash, token)

        login = self.login(user.email, "Strong12345!")
        self.assertEqual(login.status_code, 403)
        self.assertEqual(login.data["code"], "email_not_verified")

        verify = self.client.post(
            "/api/auth/email/verify/", {"token": token}, format="json"
        )
        self.assertEqual(verify.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.email_verified)

        self.assertEqual(self.login(user.email, "Strong12345!").status_code, 200)

        reused = self.client.post(
            "/api/auth/email/verify/", {"token": token}, format="json"
        )
        self.assertEqual(reused.status_code, 400)
        self.assertEqual(reused.data["code"], "invalid_token")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_expired_verification_token_rejected(self):
        user, token = self._register()
        obj = EmailVerificationToken.objects.get(user=user)
        obj.expires_at = timezone.now() - timedelta(minutes=1)
        obj.save(update_fields=["expires_at"])

        resp = self.client.post(
            "/api/auth/email/verify/", {"token": token}, format="json"
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.data["code"], "invalid_token")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_resend_is_generic_and_sends_new_token(self):
        user, _ = self._register()
        EmailVerificationToken.objects.filter(user=user).update(
            created_at=timezone.now()
            - timedelta(seconds=settings.SECURITY["EMAIL_VERIFICATION_RESEND_SECONDS"] + 1)
        )

        resp = self.client.post(
            "/api/auth/email/resend/", {"email": user.email}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("tasdiqlash havolasi", resp.data["detail"].lower())
        self.assertEqual(len(mail.outbox), 2)

        unknown = self.client.post(
            "/api/auth/email/resend/", {"email": "nobody@test.local"}, format="json"
        )
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(len(mail.outbox), 2)


class AuthorizationTests(BaseSetup):
    def test_c2_deny_by_default_vertical(self):
        self.login(self.viewer.email, VIEWER_PW)
        self.assertEqual(self.client.get("/api/users/").status_code, 403)
        self.assertEqual(self.client.post(f"/api/servers/{self.alpha_srv.id}/restart/").status_code, 403)

    def test_t2_vertical_denied_is_audited(self):
        self.login(self.viewer.email, VIEWER_PW)
        resp = self.client.get("/api/users/")
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(
            AuditLog.objects.filter(action="access.denied", resource="/api/users/").exists()
        )

    def test_c3_idor_server_scope(self):
        self.login(self.op_alpha.email, OPERATOR_PW)
        # Alpha operator cannot read a Beta server (object level)
        self.assertEqual(self.client.get(f"/api/servers/{self.beta_srv.id}/").status_code, 404)

    def test_c4_abac_operator_restarts_only_own_group(self):
        self.login(self.op_alpha.email, OPERATOR_PW)
        # Own group -> allowed
        ok = self.client.post(f"/api/servers/{self.alpha_srv.id}/restart/")
        self.assertEqual(ok.status_code, 200)
        # Other group -> blocked (404 due to scoped queryset)
        blocked = self.client.post(f"/api/servers/{self.beta_srv.id}/restart/")
        self.assertIn(blocked.status_code, (403, 404))

    def test_t4_mass_assignment_ignored(self):
        self.login(self.op_alpha.email, OPERATOR_PW)
        resp = self.client.patch(
            "/api/auth/me/",
            {"full_name": "Updated", "role": "admin", "is_active": False},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.op_alpha.refresh_from_db()
        self.assertEqual(self.op_alpha.base_role, "operator")  # role o'zgarmadi

    def test_c5_cannot_change_own_role(self):
        self.login(self.admin.email, ADMIN_PW)
        resp = self.client.patch(f"/api/users/{self.admin.id}/role/", {"role": "viewer"}, format="json")
        self.assertEqual(resp.status_code, 403)


class JitTests(BaseSetup):
    def test_jit_request_approve_grants_admin_1hour(self):
        self.login(self.op_alpha.email, OPERATOR_PW)
        create = self.client.post("/api/access-requests/", {"reason": "emergency"}, format="json")
        self.assertEqual(create.status_code, 201)
        req_id = create.data["id"]

        # operator cannot approve
        self.assertEqual(self.client.post(f"/api/access-requests/{req_id}/approve/").status_code, 403)

        # admin approves
        admin_client = APIClient()
        self.login(self.admin.email, ADMIN_PW, client=admin_client)
        approve = admin_client.post(f"/api/access-requests/{req_id}/approve/")
        self.assertEqual(approve.status_code, 200)

        # operator now has JIT admin rights -> can access admin endpoint
        self.assertEqual(self.client.get("/api/users/").status_code, 200)

    def test_jit_expiry_removes_admin_rights(self):
        self.login(self.op_alpha.email, OPERATOR_PW)
        create = self.client.post("/api/access-requests/", {"reason": "emergency"}, format="json")
        req = AccessRequest.objects.get(id=create.data["id"])
        req.approve(self.admin)
        self.assertEqual(self.client.get("/api/users/").status_code, 200)

        req.expires_at = timezone.now() - timedelta(minutes=1)
        req.save(update_fields=["expires_at"])
        self.assertEqual(self.client.get("/api/users/").status_code, 403)

    def test_t12_variant_rule_bypass_blocked(self):
        """T12: operator ABAC qoidasini va JIT tasdiqlashni chetlab o'ta olmaydi."""
        self.login(self.op_alpha.email, OPERATOR_PW)

        # 1) Boshqa guruh (Beta) serverini restart qilishga urinish -> rad
        blocked = self.client.post(f"/api/servers/{self.beta_srv.id}/restart/")
        self.assertIn(blocked.status_code, (403, 404))

        # 2) JIT so'rov yaratib, o'zini o'zi admin qilishga urinish
        create = self.client.post("/api/access-requests/", {"reason": "bypass"}, format="json")
        self.assertEqual(create.status_code, 201)
        req_id = create.data["id"]

        # operator approve endpointiga umuman kira olmaydi
        self.assertEqual(self.client.post(f"/api/access-requests/{req_id}/approve/").status_code, 403)

        # 3) So'rov hali tasdiqlanmagan -> admin endpointiga kirish yo'q
        self.assertEqual(self.client.get("/api/users/").status_code, 403)

        # 4) So'rov holati o'zgarmagan (pending)
        self.assertEqual(
            AccessRequest.objects.get(id=req_id).status,
            AccessRequest.Status.PENDING,
        )


class JwtTests(BaseSetup):
    def obtain(self, email, password):
        return APIClient().post(
            "/api/auth/token/", {"email": email, "password": password}, format="json"
        )

    def bearer(self, token):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return client

    def test_b5_jwt_access_token_authenticates(self):
        resp = self.obtain(self.viewer.email, VIEWER_PW)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)

        me = self.bearer(resp.data["access"]).get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["user"]["email"], self.viewer.email)

    def test_b5_jwt_expired_token_rejected(self):
        now = timezone.now()
        payload = {
            "typ": "access",
            "sub": str(self.viewer.pk),
            "ver": self.viewer.token_version,
            "iss": settings.JWT_ISSUER,
            "iat": now - timedelta(minutes=10),
            "exp": now - timedelta(minutes=1),
            "jti": "expired-test",
        }
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        resp = self.bearer(token).get("/api/auth/me/")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.data["code"], "token_expired")

    def test_b5_jwt_refresh_rotation_and_type_check(self):
        resp = self.obtain(self.op_alpha.email, OPERATOR_PW)
        access = resp.data["access"]
        refresh = resp.data["refresh"]

        # access token refresh sifatida ishlatilmaydi
        wrong_type = APIClient().post(
            "/api/auth/token/refresh/", {"refresh": access}, format="json"
        )
        self.assertEqual(wrong_type.status_code, 401)

        rotated = APIClient().post(
            "/api/auth/token/refresh/", {"refresh": refresh}, format="json"
        )
        self.assertEqual(rotated.status_code, 200)
        self.assertIn("access", rotated.data)
        self.assertEqual(
            self.bearer(rotated.data["access"]).get("/api/auth/me/").status_code, 200
        )

    def test_b5_logout_all_revokes_jwt(self):
        resp = self.obtain(self.viewer.email, VIEWER_PW)
        client = self.bearer(resp.data["access"])
        self.assertEqual(client.get("/api/auth/me/").status_code, 200)

        self.assertEqual(client.post("/api/auth/logout-all/").status_code, 200)

        # token_version oshdi -> eski access token bekor
        revoked = client.get("/api/auth/me/")
        self.assertEqual(revoked.status_code, 401)
        self.assertEqual(revoked.data["code"], "token_revoked")


class OAuthTests(BaseSetup):
    def test_t8_oauth_state_mismatch_rejected(self):
        resp = self.client.get("/api/auth/google/callback/?state=bad&code=abc")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["code"], "invalid_state")

    def test_t9_forged_id_token_rejected(self):
        with self.assertRaises(Exception):
            verify_google_id_token("garbage.token.value", "nonce")

    @override_settings(
        GOOGLE_CLIENT_ID="test-client.apps.googleusercontent.com",
        GOOGLE_CLIENT_SECRET="test-secret",
        GOOGLE_REDIRECT_URI="http://localhost:8000/api/auth/google/callback",
    )
    def test_t10_open_redirect_ignored(self):
        """T10: tashqi redirect_uri/next parametrlari e'tiborsiz qoldiriladi."""
        resp = self.client.get(
            "/api/auth/google/start/?redirect_uri=https://evil.example&next=https://evil.example"
        )
        self.assertEqual(resp.status_code, 302)
        location = resp["Location"]
        self.assertIn("accounts.google.com", location)
        self.assertIn(
            "redirect_uri=http%3A%2F%2Flocalhost%3A8000%2Fapi%2Fauth%2Fgoogle%2Fcallback",
            location,
        )
        self.assertNotIn("evil.example", location)


class CsrfTests(BaseSetup):
    def test_t11_csrf_required_for_state_change(self):
        csrf_client = APIClient(enforce_csrf_checks=True)
        self.login(self.admin.email, ADMIN_PW, client=csrf_client)

        # CSRF tokenisiz -> rad etiladi
        denied = csrf_client.patch(f"/api/users/{self.viewer.id}/role/", {"role": "operator"}, format="json")
        self.assertEqual(denied.status_code, 403)

        # CSRF token bilan -> ishlaydi
        csrf_client.get("/api/auth/csrf/")
        token = csrf_client.cookies["csrftoken"].value
        allowed = csrf_client.patch(
            f"/api/users/{self.viewer.id}/role/",
            {"role": "operator"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(allowed.status_code, 200)


class PasswordResetSecurityTests(BaseSetup):
    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_a10_reset_token_not_in_audit_and_sent_by_email(self):
        """A10/D2: token email orqali ketadi, audit jurnalga yozilmaydi, bazada faqat hash."""
        resp = self.client.post(
            "/api/auth/password-reset/request/", {"email": self.viewer.email}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

        body = mail.outbox[0].body
        self.assertIn("/reset-password?token=", body)
        token = body.split("token=")[1].splitlines()[0].strip()
        self.assertTrue(token)

        for log in AuditLog.objects.filter(action="password.reset.request"):
            self.assertNotIn(token, log.resource)
            self.assertNotIn(token, log.email)
            self.assertNotIn(token, str(log.metadata))

        stored = PasswordResetToken.objects.get(user=self.viewer)
        self.assertNotEqual(stored.token_hash, token)


class SeedDemoSecurityTests(TestCase):
    def test_seed_demo_requires_env_passwords(self):
        env = {
            "SEED_ADMIN_PASSWORD": "",
            "SEED_OPERATOR_PASSWORD": "",
            "SEED_VIEWER_PASSWORD": "",
        }
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaises(CommandError):
                call_command("seed_demo")

    def test_seed_demo_uses_env_passwords_without_printing_them(self):
        env = {
            "SEED_ADMIN_PASSWORD": "SeedAdmin#2026",
            "SEED_OPERATOR_PASSWORD": "SeedOperator#2026",
            "SEED_VIEWER_PASSWORD": "SeedViewer#2026",
        }
        out = StringIO()
        with patch.dict(os.environ, env, clear=False):
            call_command("seed_demo", stdout=out)

        admin = User.objects.get(email="admin@panel.local")
        self.assertTrue(admin.check_password(env["SEED_ADMIN_PASSWORD"]))

        output = out.getvalue()
        for value in env.values():
            self.assertNotIn(value, output)

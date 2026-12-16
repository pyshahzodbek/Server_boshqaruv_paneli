from django.urls import path

from . import views_2fa, views_auth, views_email, views_oauth, views_password, views_token

urlpatterns = [
    path("csrf/", views_auth.CsrfTokenView.as_view(), name="csrf"),
    path("register/", views_auth.RegisterView.as_view(), name="register"),
    path("email/verify/", views_email.EmailVerifyView.as_view(), name="email-verify"),
    path("email/resend/", views_email.EmailResendView.as_view(), name="email-resend"),
    path("login/", views_auth.LoginView.as_view(), name="login"),
    path("logout/", views_auth.LogoutView.as_view(), name="logout"),
    path("logout-all/", views_auth.LogoutAllView.as_view(), name="logout-all"),
    path("me/", views_auth.MeView.as_view(), name="me"),
    path("token/", views_token.TokenObtainView.as_view(), name="token-obtain"),
    path("token/refresh/", views_token.TokenRefreshView.as_view(), name="token-refresh"),
    path("token/verify/", views_token.TokenVerifyView.as_view(), name="token-verify"),
    path("google/start/", views_oauth.GoogleStartView.as_view(), name="google-start"),
    path("google/callback/", views_oauth.GoogleCallbackView.as_view(), name="google-callback"),
    path("2fa/setup/", views_2fa.TwoFASetupView.as_view(), name="2fa-setup"),
    path("2fa/verify/", views_2fa.TwoFAVerifyView.as_view(), name="2fa-verify"),
    path("2fa/disable/", views_2fa.TwoFADisableView.as_view(), name="2fa-disable"),
    path("password-reset/request/", views_password.PasswordResetRequestView.as_view(), name="pw-reset-request"),
    path("password-reset/confirm/", views_password.PasswordResetConfirmView.as_view(), name="pw-reset-confirm"),
]

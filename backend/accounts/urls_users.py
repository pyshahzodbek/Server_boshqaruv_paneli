from django.urls import path

from . import views_users

urlpatterns = [
    path("users/", views_users.UserListView.as_view(), name="user-list"),
    path("users/<int:pk>/role/", views_users.UserRoleUpdateView.as_view(), name="user-role"),
    path("users/<int:pk>/group/", views_users.UserGroupUpdateView.as_view(), name="user-group"),
    path("users/<int:pk>/block/", views_users.UserBlockView.as_view(), name="user-block"),
    path("users/<int:pk>/sessions/", views_users.UserSessionsView.as_view(), name="user-sessions"),
    path("roles/", views_users.RoleListView.as_view(), name="role-list"),
]

import os

from django.core.management.base import BaseCommand, CommandError

from accounts.models import Permission, Role, User
from servers.models import Server, ServerGroup

PERMISSIONS = {
    "server.read": "Serverlarni ko'rish",
    "server.create": "Server yaratish",
    "server.update": "Serverni tahrirlash",
    "server.delete": "Serverni o'chirish",
    "server.restart": "Serverni qayta ishga tushirish",
    "group.read": "Guruhlarni ko'rish",
    "group.crud": "Guruhlarni boshqarish",
    "user.read": "Foydalanuvchilarni ko'rish",
    "user.role": "Rol berish/olish",
    "user.block": "Foydalanuvchini bloklash",
    "role.read": "Rollarni ko'rish",
    "access_request.create": "JIT so'rov yuborish",
    "access_request.approve": "JIT so'rovni tasdiqlash",
    "audit.read": "Audit jurnalini ko'rish",
}

ROLE_PERMS = {
    "viewer": ["server.read", "group.read"],
    "operator": ["server.read", "group.read", "server.restart", "access_request.create"],
    "admin": list(PERMISSIONS.keys()),
}

# Parollar repozitoriyga yozilmaydi: faqat .env dagi SEED_* o'zgaruvchilaridan olinadi.
DEMO_USERS = [
    ("admin@panel.local", "SEED_ADMIN_PASSWORD", "Ali Admin", "admin", None),
    ("operator@panel.local", "SEED_OPERATOR_PASSWORD", "Olim Operator", "operator", "Alpha"),
    ("operator2@panel.local", "SEED_OPERATOR_PASSWORD", "Otabek Operator", "operator", "Beta"),
    ("viewer@panel.local", "SEED_VIEWER_PASSWORD", "Vasila Viewer", "viewer", "Alpha"),
]

GROUPS = ["Alpha", "Beta", "Gamma"]


def _load_seed_passwords():
    passwords = {}
    for env_key in sorted({u[1] for u in DEMO_USERS}):
        value = os.getenv(env_key, "").strip()
        if not value:
            raise CommandError(
                f"{env_key} .env faylda ko'rsatilmagan. .env.example dagi SEED_* bo'limiga qarang."
            )
        if len(value) < 10:
            raise CommandError(f"{env_key} kamida 10 belgidan iborat bo'lishi kerak.")
        passwords[env_key] = value
    return passwords


class Command(BaseCommand):
    help = "Rollar, ruxsatlar va demo ma'lumotlarni yaratadi (idempotent)."

    def handle(self, *args, **options):
        seed_passwords = _load_seed_passwords()

        perms = {}
        for code, name in PERMISSIONS.items():
            obj, _ = Permission.objects.get_or_create(codename=code, defaults={"name": name})
            perms[code] = obj

        roles = {}
        for slug, codes in ROLE_PERMS.items():
            role, _ = Role.objects.get_or_create(
                slug=slug, defaults={"name": slug.capitalize(), "description": f"{slug} roli"}
            )
            role.permissions.set([perms[c] for c in codes])
            roles[slug] = role

        groups = {}
        for gname in GROUPS:
            g, _ = ServerGroup.objects.get_or_create(name=gname)
            groups[gname] = g

        for email, password_env, full_name, role_slug, group_name in DEMO_USERS:
            user, created = User.objects.get_or_create(email=email)
            user.full_name = full_name
            user.role = roles[role_slug]
            user.group = groups.get(group_name)
            user.email_verified = True
            user.is_active = True
            user.set_password(seed_passwords[password_env])
            user.save()

        demo_servers = [
            ("alpha-web-01", "10.0.0.11", "Alpha", "running"),
            ("alpha-db-01", "10.0.0.12", "Alpha", "running"),
            ("beta-web-01", "10.0.1.21", "Beta", "running"),
            ("beta-cache-01", "10.0.1.22", "Beta", "stopped"),
            ("gamma-app-01", "10.0.2.31", "Gamma", "running"),
        ]
        for name, ip, group, status in demo_servers:
            Server.objects.get_or_create(
                name=name,
                defaults={"ip_address": ip, "group": groups[group], "status": status},
            )

        self.stdout.write(self.style.SUCCESS("Seed tayyor. Demo loginlar (parollar .env dan):"))
        for email, password_env, *_ in DEMO_USERS:
            self.stdout.write(f"  {email}  <-  {password_env}")

import re

from django.core.exceptions import ValidationError


class ComplexityValidator:
    """A3: parol kamida 1 harf va 1 raqam bo'lishi (uzunlik MinimumLengthValidator'da)."""

    def validate(self, password, user=None):
        if not re.search(r"[A-Za-z]", password):
            raise ValidationError("Parolda kamida bitta harf bo'lishi kerak.")
        if not re.search(r"\d", password):
            raise ValidationError("Parolda kamida bitta raqam bo'lishi kerak.")

    def get_help_text(self):
        return "Parolda kamida bitta harf va bitta raqam bo'lishi kerak."

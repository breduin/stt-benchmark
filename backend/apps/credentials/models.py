from django.conf import settings
from django.db import models

from stt.crypto import decrypt_json, decrypt_str, encrypt_json, encrypt_str, mask_secret


class ProviderCredential(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="provider_credentials",
    )
    provider = models.CharField(max_length=32)
    encrypted_api_key = models.TextField()
    encrypted_extra = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "provider")

    def set_api_key(self, value: str) -> None:
        self.encrypted_api_key = encrypt_str(value)

    def get_api_key(self) -> str:
        return decrypt_str(self.encrypted_api_key)

    def set_extra(self, value: dict | None) -> None:
        self.encrypted_extra = encrypt_json(value or {})

    def get_extra(self) -> dict:
        return decrypt_json(self.encrypted_extra)

    @property
    def masked_key(self) -> str:
        return mask_secret(self.get_api_key())

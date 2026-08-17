from rest_framework import serializers

from stt.catalog import get_provider

from .models import ProviderCredential


class CredentialSerializer(serializers.ModelSerializer):
    api_key = serializers.CharField(write_only=True, required=False, allow_blank=False)
    extra = serializers.DictField(required=False)
    masked_key = serializers.CharField(read_only=True)

    class Meta:
        model = ProviderCredential
        fields = ("id", "provider", "api_key", "extra", "masked_key", "updated_at")
        read_only_fields = ("id", "masked_key", "updated_at")

    def validate_provider(self, value: str) -> str:
        if not get_provider(value):
            raise serializers.ValidationError("Неизвестный провайдер")
        return value

    def validate(self, attrs):
        provider = attrs.get("provider") or getattr(self.instance, "provider", None)
        extra = attrs.get("extra") or {}
        api_key = attrs.get("api_key")
        if self.instance is None and not api_key:
            raise serializers.ValidationError({"api_key": "Обязательное поле"})
        if provider == "yandex":
            folder_id = extra.get("folder_id")
            if self.instance is None and not folder_id:
                raise serializers.ValidationError({"extra": "Для Yandex нужен folder_id"})
        request = self.context.get("request")
        if self.instance is None and request:
            exists = ProviderCredential.objects.filter(user=request.user, provider=provider).exists()
            if exists:
                raise serializers.ValidationError({"provider": "Ключ уже сохранён, используйте PATCH"})
        return attrs

    def create(self, validated_data):
        api_key = validated_data.pop("api_key")
        extra = validated_data.pop("extra", {})
        cred = ProviderCredential(**validated_data)
        cred.set_api_key(api_key)
        cred.set_extra(extra)
        cred.save()
        return cred

    def update(self, instance, validated_data):
        api_key = validated_data.pop("api_key", None)
        extra = validated_data.pop("extra", None)
        if api_key:
            instance.set_api_key(api_key)
        if extra is not None:
            merged = instance.get_extra()
            merged.update(extra)
            instance.set_extra(merged)
        instance.save()
        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)
        extra = instance.get_extra()
        data["extra"] = {k: v for k, v in extra.items() if k != "api_key"}
        return data

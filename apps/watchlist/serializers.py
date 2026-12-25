from rest_framework import serializers


class AddSerializer(serializers.Serializer):
    symbol = serializers.CharField(max_length=20)

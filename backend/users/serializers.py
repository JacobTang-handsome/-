from rest_framework import serializers

from .models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    """当前用户信息（不返回 openid，由服务端持有）"""

    class Meta:
        model = CustomUser
        fields = ('id', 'phone', 'nickname', 'avatar_url', 'date_joined')
        read_only_fields = fields

from rest_framework import serializers

from posts.serializers import PostSerializer

from .models import Favorite, UnlockRecord, UserMessage


class UnlockRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnlockRecord
        fields = [
            'id',
            'buyer',
            'post',
            'paid_amount',
            'created_at',
        ]
        read_only_fields = ['id', 'buyer', 'paid_amount', 'created_at']


class FavoriteSerializer(serializers.ModelSerializer):
    post_detail = PostSerializer(source='post', read_only=True)
    post_subject = serializers.CharField(source='post.subject', read_only=True)
    post_type = serializers.CharField(source='post.post_type', read_only=True)
    post_unlock_fee = serializers.DecimalField(source='post.unlock_fee', max_digits=6, decimal_places=2, read_only=True)

    class Meta:
        model = Favorite
        fields = [
            'id',
            'user',
            'post',
            'post_detail',
            'post_subject',
            'post_type',
            'post_unlock_fee',
            'created_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'post_detail', 'post_subject', 'post_type', 'post_unlock_fee']


class UserMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.nickname', read_only=True)
    message_type_display = serializers.CharField(source='get_message_type_display', read_only=True)

    class Meta:
        model = UserMessage
        fields = [
            'id',
            'sender',
            'sender_name',
            'recipient',
            'message_type',
            'message_type_display',
            'title',
            'content',
            'is_read',
            'created_at',
        ]
        read_only_fields = ['id', 'sender', 'created_at', 'sender_name', 'message_type_display']

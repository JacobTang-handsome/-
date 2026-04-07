from rest_framework import serializers

from .models import Favorite, Post, Resume, UnlockRecord, UserMessage, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            'id',
            'user',
            'real_name',
            'chsi_code',
            'is_chsi_verified',
            'location',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class PostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = [
            'id',
            'author',
            'post_type',
            'subject',
            'content',
            'location',
            'unlock_fee',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'author', 'created_at', 'updated_at']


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
    post_subject = serializers.CharField(source='post.subject', read_only=True)
    post_type = serializers.CharField(source='post.post_type', read_only=True)
    post_unlock_fee = serializers.DecimalField(source='post.unlock_fee', max_digits=6, decimal_places=2, read_only=True)

    class Meta:
        model = Favorite
        fields = [
            'id',
            'user',
            'post',
            'post_subject',
            'post_type',
            'post_unlock_fee',
            'created_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'post_subject', 'post_type', 'post_unlock_fee']


class UserMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.nickname', read_only=True)

    class Meta:
        model = UserMessage
        fields = [
            'id',
            'sender',
            'sender_name',
            'recipient',
            'title',
            'content',
            'is_read',
            'created_at',
        ]
        read_only_fields = ['id', 'sender', 'recipient', 'created_at', 'sender_name']


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = [
            'id',
            'user',
            'education',
            'school',
            'major',
            'graduation_year',
            'expected_subject',
            'intro',
            'experience',
            'updated_at',
        ]
        read_only_fields = ['id', 'user', 'updated_at']


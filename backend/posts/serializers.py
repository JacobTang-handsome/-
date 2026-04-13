from rest_framework import serializers

from .models import Post


class PostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.nickname', read_only=True)
    author_role = serializers.CharField(source='author.role', read_only=True)
    author_is_demo = serializers.BooleanField(source='author.is_demo', read_only=True)
    post_type_display = serializers.CharField(source='get_post_type_display', read_only=True)
    author_exposure_score = serializers.DecimalField(source='author.exposure_score', max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model = Post
        fields = [
            'id',
            'author',
            'author_name',
            'author_role',
            'author_is_demo',
            'author_exposure_score',
            'post_type',
            'post_type_display',
            'subject',
            'content',
            'location',
            'unlock_fee',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'author',
            'author_name',
            'author_role',
            'author_is_demo',
            'author_exposure_score',
            'post_type',
            'post_type_display',
            'created_at',
            'updated_at',
        ]

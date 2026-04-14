from rest_framework import serializers

from .models import Post


class PostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.nickname', read_only=True)
    author_avatar_url = serializers.CharField(source='author.avatar_url', read_only=True)
    author_role = serializers.CharField(source='author.role', read_only=True)
    author_is_demo = serializers.BooleanField(source='author.is_demo', read_only=True)
    post_type_display = serializers.CharField(source='get_post_type_display', read_only=True)
    author_exposure_score = serializers.DecimalField(source='author.exposure_score', max_digits=8, decimal_places=2, read_only=True)
    author_total_score = serializers.DecimalField(source='author.total_score', max_digits=10, decimal_places=2, read_only=True)
    author_success_rate = serializers.SerializerMethodField()
    author_completed_order_count = serializers.IntegerField(source='author.completed_order_count', read_only=True)
    active_candidate_count = serializers.SerializerMethodField()
    viewer_intent_status = serializers.SerializerMethodField()
    has_active_order = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            'id',
            'author',
            'author_name',
            'author_avatar_url',
            'author_role',
            'author_is_demo',
            'author_exposure_score',
            'author_total_score',
            'author_success_rate',
            'author_completed_order_count',
            'post_type',
            'post_type_display',
            'subject',
            'content',
            'location',
            'unlock_fee',
            'active_candidate_count',
            'viewer_intent_status',
            'has_active_order',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'author',
            'author_name',
            'author_avatar_url',
            'author_role',
            'author_is_demo',
            'author_exposure_score',
            'author_total_score',
            'author_success_rate',
            'author_completed_order_count',
            'post_type',
            'post_type_display',
            'active_candidate_count',
            'viewer_intent_status',
            'has_active_order',
            'created_at',
            'updated_at',
        ]

    def get_author_success_rate(self, obj):
        completed = int(obj.author.completed_order_count or 0)
        failed = int(obj.author.cancel_or_fail_count or 0)
        ended = completed + failed
        if ended == 0:
            return 0
        return round((completed / ended) * 100, 2)

    def get_active_candidate_count(self, obj):
        from transactions.models import HireIntent

        return obj.hire_intents.filter(
            status__in=[
                HireIntent.Status.PENDING,
                HireIntent.Status.SELECTED,
                HireIntent.Status.FROZEN,
            ]
        ).count()

    def get_viewer_intent_status(self, obj):
        request = self.context.get('request')
        if not request or request.user.is_anonymous or request.user.id == obj.author_id:
            return ''
        from transactions.models import HireIntent

        intent = obj.hire_intents.filter(candidate_user=request.user).order_by('-created_at').first()
        if not intent:
            return ''
        return intent.status

    def get_has_active_order(self, obj):
        from transactions.services import ACTIVE_ORDER_STATUSES

        return obj.match_orders.filter(status__in=ACTIVE_ORDER_STATUSES).exists()

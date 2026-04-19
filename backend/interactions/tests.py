from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from interactions.models import UserFeedback


User = get_user_model()


class UserFeedbackApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='feedback_user',
            wechat_openid='wx_feedback_user',
            password='StrongPass123!',
            nickname='反馈用户',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_authenticated_user_can_submit_feedback(self):
        response = self.client.post(
            reverse('feedbacks-list'),
            {
                'title': '首页建议',
                'contact': 'wx:demo123',
                'source_page': 'home',
                'content': '希望首页可以直接提交意见反馈，方便联系平台。',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(UserFeedback.objects.count(), 1)
        feedback = UserFeedback.objects.get()
        self.assertEqual(feedback.user, self.user)
        self.assertEqual(feedback.status, UserFeedback.Status.PENDING)
        self.assertEqual(feedback.source_page, 'home')

    def test_feedback_list_only_returns_current_user_items(self):
        other = User.objects.create_user(
            username='other_feedback_user',
            wechat_openid='wx_feedback_other',
            password='StrongPass123!',
            nickname='其他用户',
        )
        UserFeedback.objects.create(user=self.user, title='我的反馈', content='我的反馈内容')
        UserFeedback.objects.create(user=other, title='别人的反馈', content='别人的反馈内容')

        response = self.client.get(reverse('feedbacks-list'))

        self.assertEqual(response.status_code, 200)
        rows = response.data['results'] if isinstance(response.data, dict) else response.data
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['title'], '我的反馈')

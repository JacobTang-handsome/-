from celery import shared_task
from django.contrib.auth import get_user_model

from .services import create_system_message_now, create_user_message_now


User = get_user_model()


@shared_task(name='interactions.create_system_message')
def create_system_message_task(*, recipient_id, title, content):
    recipient = User.objects.get(pk=recipient_id)
    create_system_message_now(recipient=recipient, title=title, content=content)


@shared_task(name='interactions.create_user_message')
def create_user_message_task(*, sender_id, recipient_id, title, content):
    sender = User.objects.get(pk=sender_id)
    recipient = User.objects.get(pk=recipient_id)
    create_user_message_now(sender=sender, recipient=recipient, title=title, content=content)

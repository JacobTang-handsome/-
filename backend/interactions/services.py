from django.conf import settings
from django.db import transaction

from .models import UserMessage


def create_system_message_now(*, recipient, title, content):
    return UserMessage.objects.create(
        recipient=recipient,
        title=title,
        content=content,
        message_type=UserMessage.MessageType.SYSTEM,
    )


def create_user_message_now(*, sender, recipient, title, content):
    return UserMessage.objects.create(
        sender=sender,
        recipient=recipient,
        title=title,
        content=content,
        message_type=UserMessage.MessageType.USER,
    )


def _dispatch_async_message(task, **kwargs):
    if not settings.ASYNC_TASKS_ENABLED:
        return None

    transaction.on_commit(lambda: task.delay(**kwargs))
    return None


def create_system_message(*, recipient, title, content):
    if settings.ASYNC_TASKS_ENABLED:
        from .tasks import create_system_message_task

        return _dispatch_async_message(
            create_system_message_task,
            recipient_id=recipient.id,
            title=title,
            content=content,
        )
    return create_system_message_now(recipient=recipient, title=title, content=content)


def create_user_message(*, sender, recipient, title, content):
    if settings.ASYNC_TASKS_ENABLED:
        from .tasks import create_user_message_task

        return _dispatch_async_message(
            create_user_message_task,
            sender_id=sender.id,
            recipient_id=recipient.id,
            title=title,
            content=content,
        )
    return create_user_message_now(sender=sender, recipient=recipient, title=title, content=content)

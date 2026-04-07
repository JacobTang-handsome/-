from .models import UserMessage


def create_system_message(*, recipient, title, content):
    return UserMessage.objects.create(
        recipient=recipient,
        title=title,
        content=content,
        message_type=UserMessage.MessageType.SYSTEM,
    )


def create_user_message(*, sender, recipient, title, content):
    return UserMessage.objects.create(
        sender=sender,
        recipient=recipient,
        title=title,
        content=content,
        message_type=UserMessage.MessageType.USER,
    )

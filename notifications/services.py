from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from .models import Notification

def notify_user(user, message):
    if getattr(user, "preferences", None) and user.preferences.in_app_notification:
        Notification.objects.create(
            user=user,
            message=message,
            date=timezone.now()
        )

    if getattr(user, "preferences", None) and user.preferences.email_notification:
        if user.email:
            send_mail(
                subject="Nouvelle notification",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
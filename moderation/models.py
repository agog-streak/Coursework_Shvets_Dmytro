
from django.conf import settings
from django.db import models


class Report(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Очікує перевірки'
        RESOLVED = 'resolved', 'Розглянуто'
        REJECTED = 'rejected', 'Відхилено'

    comment = models.ForeignKey(
        'posts.Comment',
        on_delete=models.CASCADE,
        related_name='reports'
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports'
    )
    reason = models.TextField(max_length=1000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Скарга #{self.pk}'


class CommentModeration(models.Model):
    comment = models.ForeignKey(
        'posts.Comment',
        on_delete=models.CASCADE,
        related_name='moderation_history'
    )
    moderator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='moderation_actions'
    )
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Модерація коментаря #{self.comment_id}'


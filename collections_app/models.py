
from django.conf import settings
from django.db import models


class Collection(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='collections'
    )
    posts = models.ManyToManyField(
        'posts.Post',
        through='CollectionPost',
        related_name='collections'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class CollectionPost(models.Model):
    collection = models.ForeignKey(
        Collection,
        on_delete=models.CASCADE
    )
    post = models.ForeignKey(
        'posts.Post',
        on_delete=models.CASCADE
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['collection', 'post'],
                name='unique_collection_post'
            )
        ]

    def __str__(self):
        return f'{self.collection} — {self.post}'

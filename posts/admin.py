
from django.contrib import admin
from .models import (
    Category, Post, Comment,
    SavedPost, PostRevision
)

admin.site.register(Category)
admin.site.register(Post)
admin.site.register(Comment)
admin.site.register(SavedPost)
admin.site.register(PostRevision)


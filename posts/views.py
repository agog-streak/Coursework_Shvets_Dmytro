from django.db.models import F
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .forms import PostForm, CommentForm
from .models import Post, Category, Comment, PostRevision, SavedPost


def is_author(user):
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or user.groups.filter(name='Author').exists()
        )
    )


def post_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')

    posts = Post.objects.select_related(
        'author', 'category'
    ).order_by('-created_at')

    categories = Category.objects.all().order_by('name')

    if query:
        posts = posts.filter(
            Q(title__icontains=query) |
            Q(content__icontains=query)
        )

    if category_id.isdigit():
        posts = posts.filter(category_id=int(category_id))

    return render(request, 'posts/post_list.html', {
        'posts': posts,
        'categories': categories,
        'query': query,
        'selected_category': category_id,
    })



def post_detail(request, pk):
    post = get_object_or_404(
        Post.objects.select_related('author', 'category'),
        pk=pk
    )

    # Один перегляд на допис за одну сесію
    session_key = f'viewed_post_{post.pk}'

    if not request.session.get(session_key, False):
        Post.objects.filter(pk=post.pk).update(
            views_count=F('views_count') + 1
        )
        request.session[session_key] = True

        post.refresh_from_db(fields=['views_count'])

    comments = Comment.objects.filter(
        post=post,
        is_hidden=False
    ).select_related('author').order_by('created_at')

    is_saved = False
    user_collections = []

    if request.user.is_authenticated:
        is_saved = SavedPost.objects.filter(
            user=request.user,
            post=post
        ).exists()

        from collections_app.models import Collection

        user_collections = Collection.objects.filter(
            owner=request.user
        ).order_by('title')

    return render(request, 'posts/post_detail.html', {
        'post': post,
        'comments': comments,
        'comment_form': CommentForm(),
        'is_saved': is_saved,
        'user_collections': user_collections,
    })


@login_required
def post_create(request):
    if not is_author(request.user):
        raise PermissionDenied

    if request.method == 'POST':
        form = PostForm(request.POST)

        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('post_detail', pk=post.pk)
    else:
        form = PostForm()

    return render(request, 'posts/post_form.html', {
        'form': form,
        'page_title': 'Створити допис',
    })


@login_required
def post_edit(request, pk):
    if not is_author(request.user):
        raise PermissionDenied

    if request.method == 'POST':
        with transaction.atomic():
            post = get_object_or_404(
                Post.objects.select_for_update(),
                pk=pk
            )

            if post.author_id != request.user.id:
                raise PermissionDenied

            old_title = post.title
            old_content = post.content

            form = PostForm(request.POST, instance=post)

            if form.is_valid():
                updated_post = form.save(commit=False)

                if (
                    old_title != updated_post.title
                    or old_content != updated_post.content
                ):
                    PostRevision.objects.create(
                        post=post,
                        title=old_title,
                        content=old_content,
                        edited_by=request.user
                    )

                updated_post.save()
                return redirect('post_detail', pk=post.pk)
    else:
        post = get_object_or_404(Post, pk=pk)

        if post.author_id != request.user.id:
            raise PermissionDenied

        form = PostForm(instance=post)

    return render(request, 'posts/post_form.html', {
        'form': form,
        'page_title': 'Редагувати допис',
    })


@login_required
@require_POST
def comment_create(request, pk):
    post = get_object_or_404(Post, pk=pk)
    form = CommentForm(request.POST)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect('post_detail', pk=post.pk)

    comments = post.comments.filter(
        is_hidden=False
    ).select_related('author').order_by('created_at')

    return render(request, 'posts/post_detail.html', {
        'post': post,
        'comments': comments,
        'comment_form': form,
    }, status=400)

@login_required
def post_history(request, pk):
    post = get_object_or_404(
        Post.objects.select_related('author'),
        pk=pk
    )

    if (
        post.author_id != request.user.id
        and not request.user.is_superuser
    ):
        raise PermissionDenied

    revisions = PostRevision.objects.filter(
        post=post
    ).select_related('edited_by').order_by('-created_at')

    return render(request, 'posts/post_history.html', {
        'post': post,
        'revisions': revisions,
    })


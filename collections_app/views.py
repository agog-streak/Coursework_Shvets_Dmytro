
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from posts.models import Post, SavedPost
from .models import Collection, CollectionPost
from .forms import CollectionForm


@login_required
def saved_posts(request):
    saved = SavedPost.objects.filter(
        user=request.user
    ).select_related(
        'post', 'post__author', 'post__category'
    ).order_by('-created_at')

    return render(request, 'collections/saved_posts.html', {
        'saved': saved
    })


@login_required
@require_POST
def toggle_saved_post(request, pk):
    post = get_object_or_404(Post, pk=pk)

    saved, created = SavedPost.objects.get_or_create(
        user=request.user,
        post=post
    )

    if not created:
        saved.delete()

    return redirect('post_detail', pk=post.pk)


@login_required
def collection_list(request):
    collections = Collection.objects.filter(
        owner=request.user
    ).order_by('-created_at')

    return render(request, 'collections/collection_list.html', {
        'collections': collections
    })


@login_required
def collection_create(request):
    if request.method == 'POST':
        form = CollectionForm(request.POST)

        if form.is_valid():
            collection = form.save(commit=False)
            collection.owner = request.user
            collection.save()

            return redirect('collection_detail', pk=collection.pk)
    else:
        form = CollectionForm()

    return render(request, 'collections/collection_form.html', {
        'form': form,
        'page_title': 'Створити добірку'
    })


@login_required
def collection_edit(request, pk):
    collection = get_object_or_404(
        Collection,
        pk=pk,
        owner=request.user
    )

    if request.method == 'POST':
        form = CollectionForm(request.POST, instance=collection)

        if form.is_valid():
            form.save()
            return redirect('collection_detail', pk=collection.pk)
    else:
        form = CollectionForm(instance=collection)

    return render(request, 'collections/collection_form.html', {
        'form': form,
        'page_title': 'Редагувати добірку'
    })


@login_required
def collection_detail(request, pk):
    collection = get_object_or_404(
        Collection,
        pk=pk,
        owner=request.user
    )

    collection_posts = CollectionPost.objects.filter(
        collection=collection
    ).select_related('post', 'post__author')

    return render(request, 'collections/collection_detail.html', {
        'collection': collection,
        'collection_posts': collection_posts
    })


@login_required
@require_POST
def add_post_to_collection(request, pk):
    post = get_object_or_404(Post, pk=pk)

    collection_id = request.POST.get('collection_id')

    collection = get_object_or_404(
        Collection,
        pk=collection_id,
        owner=request.user
    )

    CollectionPost.objects.get_or_create(
        collection=collection,
        post=post
    )

    return redirect('post_detail', pk=post.pk)


@login_required
@require_POST
def remove_post_from_collection(request, collection_pk, post_pk):
    collection = get_object_or_404(
        Collection,
        pk=collection_pk,
        owner=request.user
    )

    CollectionPost.objects.filter(
        collection=collection,
        post_id=post_pk
    ).delete()

    return redirect('collection_detail', pk=collection.pk)


@login_required
@require_POST
def collection_delete(request, pk):
    collection = get_object_or_404(
        Collection,
        pk=pk,
        owner=request.user
    )

    collection.delete()

    return redirect('collection_list')

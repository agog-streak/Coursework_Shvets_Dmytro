
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from posts.models import Comment
from .models import Report, CommentModeration
from .forms import ReportForm, HideCommentForm


def is_moderator(user):
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or user.groups.filter(name='Moderator').exists()
        )
    )


@login_required
@require_POST
def report_comment(request, pk):
    comment = get_object_or_404(
        Comment,
        pk=pk,
        is_hidden=False
    )

    form = ReportForm(request.POST)

    if form.is_valid():
        report = form.save(commit=False)
        report.comment = comment
        report.reporter = request.user
        report.save()

        return redirect('post_detail', pk=comment.post_id)

    return render(request, 'moderation/report_form.html', {
        'form': form,
        'comment': comment,
    }, status=400)


@login_required
def moderation_dashboard(request):
    if not is_moderator(request.user):
        raise PermissionDenied

    reports = Report.objects.select_related(
        'comment',
        'comment__post',
        'reporter'
    ).filter(
        status='pending'
    ).order_by('created_at')

    return render(request, 'moderation/dashboard.html', {
        'reports': reports
    })


@login_required
def report_detail(request, pk):
    if not is_moderator(request.user):
        raise PermissionDenied

    report = get_object_or_404(
        Report.objects.select_related(
            'comment',
            'comment__author',
            'comment__post',
            'reporter'
        ),
        pk=pk
    )

    return render(request, 'moderation/report_detail.html', {
        'report': report,
        'hide_form': HideCommentForm(),
    })


@login_required
@require_POST
def hide_comment(request, pk):
    if not is_moderator(request.user):
        raise PermissionDenied

    form = HideCommentForm(request.POST)

    if not form.is_valid():
        report = get_object_or_404(Report, pk=pk)
        return render(request, 'moderation/report_detail.html', {
            'report': report,
            'hide_form': form,
        }, status=400)

    with transaction.atomic():
        report = get_object_or_404(
            Report.objects.select_for_update(),
            pk=pk
        )

        if report.status != 'pending':
            return redirect('report_detail', pk=report.pk)

        comment = Comment.objects.select_for_update().get(
            pk=report.comment_id
        )

        if not comment.is_hidden:
            comment.is_hidden = True
            comment.save(update_fields=['is_hidden'])

            CommentModeration.objects.create(
                comment=comment,
                moderator=request.user,
                reason=form.cleaned_data['reason']
            )

        Report.objects.filter(
            comment=comment,
            status='pending'
        ).update(status='resolved')

    return redirect('moderation_dashboard')


@login_required
@require_POST
def reject_report(request, pk):
    if not is_moderator(request.user):
        raise PermissionDenied

    with transaction.atomic():
        report = get_object_or_404(
            Report.objects.select_for_update(),
            pk=pk
        )

        if report.status == 'pending':
            report.status = 'rejected'
            report.save(update_fields=['status'])

    return redirect('moderation_dashboard')

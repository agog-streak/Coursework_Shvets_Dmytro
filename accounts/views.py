from django.contrib.auth import login
from django.contrib.auth.models import Group
from django.db import transaction
from django.shortcuts import render, redirect

from .forms import RegisterForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                reader_group, _ = Group.objects.get_or_create(
                    name='Reader'
                )
                user.groups.add(reader_group)

            login(request, user)
            return redirect('post_list')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {
        'form': form
    })

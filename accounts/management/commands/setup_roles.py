from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Створює групи та призначає дозволи'

    def handle(self, *args, **options):
        role_permissions = {
            'Reader': [],
            'Author': [
                'posts.add_post',
            ],
            'Moderator': [
                'moderation.view_report',
                'moderation.change_report',
                'posts.change_comment',
                'moderation.add_commentmoderation',
            ],
        }

        for role_name, permissions in role_permissions.items():
            group, _ = Group.objects.get_or_create(
                name=role_name
            )
            group.permissions.clear()

            for permission_name in permissions:
                app_label, codename = permission_name.split('.')

                permission = Permission.objects.get(
                    content_type__app_label=app_label,
                    codename=codename
                )
                group.permissions.add(permission)

            self.stdout.write(
                self.style.SUCCESS(
                    f'Роль {role_name} налаштована'
                )
            )
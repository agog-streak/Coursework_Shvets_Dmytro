
from time import perf_counter

from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.urls import reverse
from django.db import IntegrityError, transaction

from posts.models import (
    Category,
    Post,
    Comment,
    SavedPost,
    PostRevision,
)

from collections_app.models import Collection
from moderation.models import Report, CommentModeration


class BlogTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        # Створення ролей
        reader_group, _ = Group.objects.get_or_create(
            name="Reader"
        )
        author_group, _ = Group.objects.get_or_create(
            name="Author"
        )
        moderator_group, _ = Group.objects.get_or_create(
            name="Moderator"
        )

        # Створення користувачів
        cls.reader = User.objects.create_user(
            username="test_reader",
            password="TestPass123!"
        )

        cls.author = User.objects.create_user(
            username="test_author",
            password="TestPass123!"
        )

        cls.moderator = User.objects.create_user(
            username="test_moderator",
            password="TestPass123!"
        )

        cls.other_author = User.objects.create_user(
            username="other_author",
            password="TestPass123!"
        )

        cls.reader.groups.add(reader_group)
        cls.author.groups.add(author_group)
        cls.moderator.groups.add(moderator_group)
        cls.other_author.groups.add(author_group)

        # Створення категорій
        cls.category = Category.objects.create(
            name="Програмування",
            slug="programming"
        )

        cls.other_category = Category.objects.create(
            name="Технології",
            slug="technology"
        )

        # Створення дописів
        cls.post = Post.objects.create(
            title="Основи Python",
            content="Тестовий текст допису.",
            author=cls.author,
            category=cls.category
        )

        cls.other_post = Post.objects.create(
            title="Сучасні технології",
            content="Огляд сучасних технологій.",
            author=cls.other_author,
            category=cls.other_category
        )

        # Створення коментаря
        cls.comment = Comment.objects.create(
            post=cls.post,
            author=cls.reader,
            content="Тестовий коментар."
        )

        # Створення тематичної добірки
        cls.collection = Collection.objects.create(
            title="Програмування",
            description="Тестова добірка",
            owner=cls.author
        )

    # ==========================================
    # TC-01. Створення та валідація дописів
    # ==========================================

    def test_01_create_post(self):
        self.client.force_login(self.author)

        url = reverse("post_create")

        response = self.client.post(
            url,
            {
                "title": "Новий допис",
                "content": "Текст нового допису.",
                "category": self.category.pk
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Post.objects.filter(
                title="Новий допис",
                author=self.author
            ).exists()
        )

        # Перевірка порожнього допису
        initial_count = Post.objects.count()

        self.client.post(
            url,
            {
                "title": "Порожній допис",
                "content": "",
                "category": self.category.pk
            }
        )

        self.assertEqual(
            Post.objects.count(),
            initial_count
        )

    # ==========================================
    # TC-02. Розмежування прав доступу
    # ==========================================

    def test_02_reader_cannot_create_post(self):
        self.client.force_login(self.reader)

        response = self.client.post(
            reverse("post_create"),
            {
                "title": "Заборонений допис",
                "content": "Тест прав доступу.",
                "category": self.category.pk
            }
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            Post.objects.filter(
                title="Заборонений допис"
            ).exists()
        )

        # Читач не має доступу до панелі модерації
        response = self.client.get(
            reverse("moderation_dashboard")
        )

        self.assertEqual(response.status_code, 403)

        # Неавторизований користувач
        self.client.logout()

        response = self.client.get(
            reverse("post_create")
        )

        self.assertEqual(response.status_code, 302)

    # ==========================================
    # TC-03. Пошук та фільтрація дописів
    # ==========================================

    def test_03_search_posts(self):
        url = reverse("post_list")

        # Пошук наявного допису
        response = self.client.get(
            url,
            {"q": "Python"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Основи Python")
        self.assertNotContains(
            response,
            "Сучасні технології"
        )

        # Пошук неіснуючого допису
        response = self.client.get(
            url,
            {"q": "zzzz123456"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Основи Python")

        # Фільтрація за категорією
        response = self.client.get(
            url,
            {"category": self.category.pk}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Основи Python")
        self.assertNotContains(
            response,
            "Сучасні технології"
        )

    # ==========================================
    # TC-04. Валідація коментарів та захист XSS
    # ==========================================

    def test_04_comment_validation(self):
        self.client.force_login(self.reader)

        url = reverse(
            "comment_create",
            args=[self.post.pk]
        )

        initial_count = Comment.objects.count()

        # Некоректні коментарі
        invalid_comments = [
            "",
            "   ",
            "А" * 1001
        ]

        for content in invalid_comments:
            with self.subTest(length=len(content)):
                self.client.post(
                    url,
                    {"content": content}
                )

                self.assertEqual(
                    Comment.objects.count(),
                    initial_count
                )

        # Коректний коментар
        response = self.client.post(
            url,
            {"content": "Коректний коментар"}
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Comment.objects.filter(
                post=self.post,
                author=self.reader,
                content="Коректний коментар"
            ).exists()
        )

        # Перевірка захисту від XSS
        payload = "<script>alert('XSS_TEST')</script>"

        self.client.post(
            url,
            {"content": payload}
        )

        response = self.client.get(
            reverse(
                "post_detail",
                args=[self.post.pk]
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, payload)

    # ==========================================
    # TC-05. Збереження та видалення допису
    # ==========================================

    def test_05_save_post(self):
        self.client.force_login(self.reader)

        url = reverse(
            "toggle_saved_post",
            args=[self.post.pk]
        )

        # Додавання до збережених
        self.client.post(url)

        self.assertEqual(
            SavedPost.objects.filter(
                user=self.reader,
                post=self.post
            ).count(),
            1
        )

        # Перевірка сторінки збережених дописів
        response = self.client.get(
            reverse("saved_posts")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.title)

        # Видалення зі збережених
        self.client.post(url)

        self.assertFalse(
            SavedPost.objects.filter(
                user=self.reader,
                post=self.post
            ).exists()
        )

        # Повторне додавання
        self.client.post(url)

        self.assertEqual(
            SavedPost.objects.filter(
                user=self.reader,
                post=self.post
            ).count(),
            1
        )

    # ==========================================
    # TC-06. Керування тематичними добірками
    # ==========================================

    def test_06_collection_permissions(self):
        # Створення власної добірки
        self.client.force_login(self.reader)

        response = self.client.post(
            reverse("collection_create"),
            {
                "title": "Моя добірка",
                "description": "Тестова добірка читача"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Collection.objects.filter(
                owner=self.reader,
                title="Моя добірка"
            ).exists()
        )

        # Заборона редагування чужої добірки
        url = reverse(
            "collection_edit",
            args=[self.collection.pk]
        )

        response = self.client.post(
            url,
            {
                "title": "Змінена добірка",
                "description": "Несанкціонована зміна"
            }
        )

        self.assertIn(
            response.status_code,
            [403, 404]
        )

        self.collection.refresh_from_db()

        self.assertEqual(
            self.collection.title,
            "Програмування"
        )

        # Редагування власної добірки
        self.client.force_login(self.author)

        response = self.client.post(
            url,
            {
                "title": "Оновлена добірка",
                "description": "Оновлений опис"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.collection.refresh_from_db()

        self.assertEqual(
            self.collection.title,
            "Оновлена добірка"
        )

    # ==========================================
    # TC-07. Подання та валідація скарги
    # ==========================================

    def test_07_report_comment(self):
        self.client.force_login(self.reader)

        url = reverse(
            "report_comment",
            args=[self.comment.pk]
        )

        initial_count = Report.objects.count()

        # Скарга без причини
        self.client.post(
            url,
            {"reason": ""}
        )

        self.assertEqual(
            Report.objects.count(),
            initial_count
        )

        # Скарга з коректною причиною
        response = self.client.post(
            url,
            {"reason": "Порушення правил"}
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Report.objects.filter(
                comment=self.comment,
                reporter=self.reader,
                status="pending"
            ).exists()
        )

        # Скарга відображається модератору
        self.client.force_login(self.moderator)

        response = self.client.get(
            reverse("moderation_dashboard")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Порушення правил"
        )

    # ==========================================
    # TC-08. Модерація коментарів
    # ==========================================

    def test_08_moderation(self):
        report = Report.objects.create(
            comment=self.comment,
            reporter=self.reader,
            reason="Порушення правил",
            status="pending"
        )

        url = reverse(
            "hide_comment",
            args=[report.pk]
        )

        # Читач не може приховувати коментарі
        self.client.force_login(self.reader)

        response = self.client.post(
            url,
            {"reason": "Несанкціонована модерація"}
        )

        self.assertEqual(response.status_code, 403)

        self.comment.refresh_from_db()
        self.assertFalse(self.comment.is_hidden)

        # Модератор не може приховати без причини
        self.client.force_login(self.moderator)

        self.client.post(
            url,
            {"reason": ""}
        )

        self.comment.refresh_from_db()
        self.assertFalse(self.comment.is_hidden)

        # Успішне приховування коментаря
        response = self.client.post(
            url,
            {"reason": "Порушення правил спілкування"}
        )

        self.assertEqual(response.status_code, 302)

        self.comment.refresh_from_db()
        report.refresh_from_db()

        self.assertTrue(self.comment.is_hidden)
        self.assertEqual(report.status, "resolved")

        self.assertTrue(
            CommentModeration.objects.filter(
                comment=self.comment,
                moderator=self.moderator,
                reason="Порушення правил спілкування"
            ).exists()
        )

        # Прихований коментар не відображається
        self.client.force_login(self.reader)

        response = self.client.get(
            reverse(
                "post_detail",
                args=[self.post.pk]
            )
        )

        self.assertNotContains(
            response,
            "Тестовий коментар."
        )

        # Перевірка відхилення скарги
        new_comment = Comment.objects.create(
            post=self.post,
            author=self.reader,
            content="Допустимий коментар"
        )

        new_report = Report.objects.create(
            comment=new_comment,
            reporter=self.reader,
            reason="Тестова скарга",
            status="pending"
        )

        self.client.force_login(self.moderator)

        response = self.client.post(
            reverse(
                "reject_report",
                args=[new_report.pk]
            )
        )

        self.assertEqual(response.status_code, 302)

        new_report.refresh_from_db()
        new_comment.refresh_from_db()

        self.assertEqual(
            new_report.status,
            "rejected"
        )

        self.assertFalse(new_comment.is_hidden)

    # ==========================================
    # TC-09. Редагування та історія редакцій
    # ==========================================

    def test_09_post_revision(self):
        self.client.force_login(self.author)

        old_title = self.post.title
        old_content = self.post.content

        url = reverse(
            "post_edit",
            args=[self.post.pk]
        )

        # Редагування власного допису
        response = self.client.post(
            url,
            {
                "title": "Оновлений допис",
                "content": "Оновлений текст допису.",
                "category": self.category.pk
            }
        )

        self.assertEqual(response.status_code, 302)

        self.post.refresh_from_db()

        self.assertEqual(
            self.post.title,
            "Оновлений допис"
        )

        self.assertEqual(
            self.post.content,
            "Оновлений текст допису."
        )

        # Збереження попередньої редакції
        self.assertTrue(
            PostRevision.objects.filter(
                post=self.post,
                title=old_title,
                content=old_content,
                edited_by=self.author
            ).exists()
        )

        initial_revisions = PostRevision.objects.filter(
            post=self.post
        ).count()

        # Читач та сторонній автор
        # не можуть редагувати чужий допис
        for user in [self.reader, self.other_author]:
            with self.subTest(user=user.username):
                self.client.force_login(user)

                response = self.client.post(
                    url,
                    {
                        "title": "Несанкціонована зміна",
                        "content": "Чужий текст",
                        "category": self.category.pk
                    }
                )

                self.assertIn(
                    response.status_code,
                    [403, 404]
                )

                self.post.refresh_from_db()

                self.assertEqual(
                    self.post.title,
                    "Оновлений допис"
                )

                self.assertEqual(
                    self.post.content,
                    "Оновлений текст допису."
                )

        self.assertEqual(
            PostRevision.objects.filter(
                post=self.post
            ).count(),
            initial_revisions
        )

    # ==========================================
    # TC-10. Лічильник переглядів
    # ==========================================

    def test_10_unique_views(self):
        initial_views = self.post.views_count

        url = reverse(
            "post_detail",
            args=[self.post.pk]
        )

        # Повторні перегляди в одній сесії
        for _ in range(3):
            response = self.client.get(url)

            self.assertEqual(
                response.status_code,
                200
            )

        self.post.refresh_from_db()

        self.assertEqual(
            self.post.views_count,
            initial_views + 1
        )

        # Перегляд з іншої сесії
        second_client = Client()

        response = second_client.get(url)

        self.assertEqual(response.status_code, 200)

        self.post.refresh_from_db()

        self.assertEqual(
            self.post.views_count,
            initial_views + 2
        )

    # ==========================================
    # TC-11. Захист від CSRF
    # ==========================================

    def test_11_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.reader)

        initial_count = Comment.objects.count()

        url = reverse(
            "comment_create",
            args=[self.post.pk]
        )

        # Запит без CSRF-токена
        response = client.post(
            url,
            {"content": "Коментар без CSRF-токена"}
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            Comment.objects.count(),
            initial_count
        )

        # Отримання коректного CSRF-токена
        response = client.get(
            reverse(
                "post_detail",
                args=[self.post.pk]
            )
        )

        self.assertEqual(response.status_code, 200)

        csrf_token = client.cookies["csrftoken"].value

        # Запит із коректним CSRF-токеном
        response = client.post(
            url,
            {
                "content": "Коментар із CSRF-токеном",
                "csrfmiddlewaretoken": csrf_token
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            Comment.objects.count(),
            initial_count + 1
        )

    # ==========================================
    # TC-12. Цілісність даних
    # ==========================================

    def test_12_unique_saved_post(self):
        SavedPost.objects.create(
            user=self.reader,
            post=self.post
        )

        # Заборона дублювання збереженого допису
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SavedPost.objects.create(
                    user=self.reader,
                    post=self.post
                )

        self.assertEqual(
            SavedPost.objects.filter(
                user=self.reader,
                post=self.post
            ).count(),
            1
        )

        # Перевірка зв'язку коментаря з дописом
        temporary_post = Post.objects.create(
            title="Тимчасовий допис",
            content="Текст",
            author=self.author,
            category=self.category
        )

        temporary_comment = Comment.objects.create(
            post=temporary_post,
            author=self.reader,
            content="Тимчасовий коментар"
        )

        comment_id = temporary_comment.pk

        temporary_post.delete()

        # Перевірка каскадного видалення
        self.assertFalse(
            Comment.objects.filter(
                pk=comment_id
            ).exists()
        )

    # ==========================================
    # TC-13. Перевірка локальної швидкодії
    # ==========================================

    def test_13_performance(self):
        urls = [
            reverse("post_list"),
            reverse(
                "post_detail",
                args=[self.post.pk]
            )
        ]

        print("\n\nPERFORMANCE TEST")

        for url in urls:
            times = []

            # 10 послідовних запитів
            for _ in range(10):
                start = perf_counter()

                response = self.client.get(url)

                elapsed = perf_counter() - start

                times.append(elapsed)

                self.assertEqual(
                    response.status_code,
                    200
                )

            average = sum(times) / len(times)
            maximum = max(times)
            minimum = min(times)

            print(f"\nURL: {url}")
            print(f"Requests: {len(times)}")
            print(f"Average: {average:.4f} s")
            print(f"Minimum: {minimum:.4f} s")
            print(f"Maximum: {maximum:.4f} s")

            # Попередній допустимий поріг — 2 секунди
            self.assertLess(maximum, 2.0)

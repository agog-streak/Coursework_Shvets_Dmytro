from time import perf_counter
from statistics import mean

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.db import connection
from django.test.utils import CaptureQueriesContext

from posts.models import Post, Category


class VolumeTests(TestCase):

    def test_data_volume(self):
        authors = [
            User.objects.create_user(
                username=f"volume_author_{i}"
            )
            for i in range(3)
        ]

        categories = [
            Category.objects.create(
                name=f"Category {i}",
                slug=f"volume-{i}"
            )
            for i in range(5)
        ]

        url = reverse("post_list")

        print("\nDATA VOLUME TEST")

        for size in [100, 1000, 10000]:

            Post.objects.all().delete()

            posts = [
                Post(
                    title=f"Python article {i}"
                    if i % 10 == 0
                    else f"Article {i}",
                    content="Synthetic test content.",
                    author=authors[i % 3],
                    category=categories[i % 5]
                )
                for i in range(size)
            ]

            Post.objects.bulk_create(
                posts, batch_size=500
            )

            self.assertEqual(Post.objects.count(), size)

            scenarios = {
                "Search": {"q": "Python"},
                "Filter": {"category": categories[0].pk}
            }

            print(f"\nPosts: {size}")

            for name, params in scenarios.items():
                times = []
                query_counts = []

                for _ in range(5):
                    with CaptureQueriesContext(connection) as queries:
                        start = perf_counter()

                        response = self.client.get(url, params)

                        elapsed = perf_counter() - start

                    self.assertEqual(response.status_code, 200)

                    times.append(elapsed)
                    query_counts.append(len(queries))

                print(
                    f"{name}: "
                    f"avg={mean(times):.4f} s; "
                    f"max={max(times):.4f} s; "
                    f"SQL avg={mean(query_counts):.1f}"
                )
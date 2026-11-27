from locust import HttpUser, task, between
import re


class BlogUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def post_list(self):
        self.client.get("/", name="Post list")

    @task(2)
    def search_posts(self):
        self.client.get(
            "/",
            params={"q": "Python"},
            name="Search"
        )

    @task(2)
    def post_detail(self):
        response = self.client.get("/", name="Catalog")

        if response.status_code == 200:
            links = re.findall(
                r'href="(/posts/\d+/)"',
                response.text
            )

            if links:
                self.client.get(
                    links[0],
                    name="Post detail"
                )
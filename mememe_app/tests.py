from django.test import TestCase


class PageTests(TestCase):
    def test_home_extends_base_template(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, 'class="brand"')
        self.assertContains(response, "Швидка гра")
        self.assertContains(response, "Створити кімнату")
        self.assertContains(response, "/static/styles.css")

    def test_room_list_page_renders_empty_state(self):
        response = self.client.get("/rooms/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Поки що кімнат немає.")

    def test_create_room_redirects_to_room_list(self):
        response = self.client.post("/rooms/create/")

        self.assertRedirects(response, "/rooms/")
        self.assertContains(self.client.get("/rooms/"), "Кімната 1")

from django.test import TestCase


class PageTests(TestCase):
    def test_home_extends_base_template(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "<h1>Mememe</h1>")
        self.assertContains(response, "/static/styles.css")

    def test_room_list_page_renders_empty_state(self):
        response = self.client.get("/rooms/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Поки що кімнат немає.")

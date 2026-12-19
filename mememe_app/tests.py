from django.test import TestCase
from .models import Room, User


class PageTests(TestCase):
    def test_home_extends_base_template(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, 'class="brand"')
        self.assertContains(response, "ШВИДКА ГРА")
        self.assertContains(response, "СТВОРИТИ КІМНАТУ")
        self.assertContains(response, "/static/styles.css")
        self.assertContains(response, '<button class="action-button" type="button">ШВИДКА ГРА</button>')
        self.assertNotContains(response, 'href="/rooms/"')
        self.assertContains(response, 'aria-label="Аватар користувача"')
        self.assertContains(response, 'class="nickname-input"')
        self.assertContains(response, 'name="nickname"')
        self.assertLess(
            response.content.index(b'class="profile-avatar"'),
            response.content.index(b'class="home-actions"'),
        )

    def test_home_displays_rooms(self):
        owner = User.objects.create(name="Гість")
        Room.objects.create(name="Кімната 1", owner=owner)

        response = self.client.get("/")

        self.assertContains(response, "Кімната 1")

    def test_room_list_page_renders_empty_state(self):
        response = self.client.get("/rooms/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Поки що кімнат немає.")

    def test_create_room_redirects_to_room_list(self):
        response = self.client.post("/rooms/create/")

        self.assertRedirects(response, "/rooms/")
        self.assertContains(self.client.get("/rooms/"), "Кімната 1")

    def test_room_detail_displays_owner_and_settings(self):
        owner = User.objects.create(name="Власник")
        participant = User.objects.create(name="Гравець")
        room = Room.objects.create(name="Кімната 1", owner=owner)
        room.participants.add(participant)

        response = self.client.get(f"/rooms/{room.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Кімната 1")
        self.assertContains(response, "Власник")
        self.assertContains(response, "Гравець")
        self.assertContains(response, "Гравці")
        self.assertContains(response, "Режими")
        self.assertContains(response, "Налаштування")
        self.assertContains(response, "НАСТІЛЬНА ВЕРСІЯ")
        self.assertContains(response, "НАМАЛЮЙ МЕМ")
        self.assertContains(response, "30 с.")
        self.assertContains(response, "1 хв.")

    def test_join_room_adds_participant_and_redirects_to_detail(self):
        owner = User.objects.create(name="Власник")
        room = Room.objects.create(name="Кімната 1", owner=owner)

        response = self.client.post(
            f"/rooms/{room.id}/join/",
            {"nickname": "Новий гравець"},
        )

        participant = User.objects.get(name="Новий гравець")
        self.assertTrue(room.participants.filter(id=participant.id).exists())
        self.assertRedirects(response, f"/rooms/{room.id}/")
        detail_response = self.client.get(f"/rooms/{room.id}/")
        self.assertContains(detail_response, "Новий гравець")

    def test_leave_room_removes_participant(self):
        owner = User.objects.create(name="Власник")
        participant = User.objects.create(name="Гравець")
        room = Room.objects.create(name="Кімната 1", owner=owner)
        room.participants.add(participant)
        session = self.client.session
        session["room_members"] = {str(room.id): participant.id}
        session.save()

        response = self.client.post(f"/rooms/{room.id}/leave/")

        self.assertRedirects(response, "/")
        self.assertFalse(Room.objects.filter(id=room.id).exists())

    def test_owner_leave_promotes_first_participant(self):
        owner = User.objects.create(name="Власник")
        first_participant = User.objects.create(name="Перший")
        second_participant = User.objects.create(name="Другий")
        room = Room.objects.create(name="Кімната 1", owner=owner)
        room.participants.add(first_participant)
        room.participants.add(second_participant)
        session = self.client.session
        session["room_members"] = {str(room.id): owner.id}
        session["owner_room_id"] = room.id
        session["nickname"] = owner.name
        session.save()

        response = self.client.post(f"/rooms/{room.id}/leave/")

        room.refresh_from_db()
        self.assertRedirects(response, "/")
        self.assertEqual(room.owner_id, first_participant.id)
        self.assertFalse(room.participants.filter(id=first_participant.id).exists())
        self.assertTrue(room.participants.filter(id=second_participant.id).exists())
        session = self.client.session
        self.assertEqual(session["room_members"][str(room.id)], first_participant.id)
        self.assertEqual(session["owner_room_id"], room.id)

    def test_owner_leave_deletes_room_without_participants(self):
        owner = User.objects.create(name="Власник")
        room = Room.objects.create(name="Кімната 1", owner=owner)
        session = self.client.session
        session["room_members"] = {str(room.id): owner.id}
        session["owner_room_id"] = room.id
        session.save()

        response = self.client.post(f"/rooms/{room.id}/leave/")

        self.assertRedirects(response, "/")
        self.assertFalse(Room.objects.filter(id=room.id).exists())

    def test_create_room_uses_submitted_nickname_as_owner(self):
        response = self.client.post("/rooms/create/", {"nickname": "Капітан"})

        room = Room.objects.get(name="Кімната 1")
        self.assertEqual(room.owner.name, "Капітан")
        self.assertRedirects(response, "/rooms/")

    def test_owner_room_detail_hides_current_player_and_enables_owner_editing(self):
        self.client.post("/rooms/create/", {"nickname": "Капітан"})
        room = Room.objects.get(name="Кімната 1")

        response = self.client.get(f"/rooms/{room.id}/")

        self.assertContains(response, 'class="room-owner"')
        self.assertContains(response, 'class="room-avatar room-avatar--owner avatar-editable"')
        self.assertContains(response, 'class="nickname-edit owner-nickname-edit"')
        self.assertContains(response, 'value="Капітан"', html=False)
        self.assertNotContains(response, 'class="current-player"')

    def test_join_link_generates_nickname_when_none_is_sent(self):
        owner = User.objects.create(name="Власник")
        room = Room.objects.create(name="Кімната 1", owner=owner)

        response = self.client.get(f"/rooms/{room.id}/join/")

        self.assertRedirects(response, f"/rooms/{room.id}/")
        room.refresh_from_db()
        self.assertEqual(room.participants.count(), 1)
        participant = room.participants.first()
        self.assertTrue(participant.name.startswith("Гравець-"))

    def test_user_can_edit_nickname_in_room(self):
        owner = User.objects.create(name="Власник")
        participant = User.objects.create(name="Старий нік")
        room = Room.objects.create(name="Кімната 1", owner=owner)
        room.participants.add(participant)
        session = self.client.session
        session["room_members"] = {str(room.id): participant.id}
        session.save()

        response = self.client.post(
            f"/rooms/{room.id}/users/{participant.id}/rename/",
            {"nickname": "Новий нік"},
        )

        participant.refresh_from_db()
        self.assertEqual(participant.name, "Новий нік")
        self.assertRedirects(response, f"/rooms/{room.id}/")

    def test_nickname_ajax_returns_json_without_save_button(self):
        owner = User.objects.create(name="Власник")
        participant = User.objects.create(name="Старий нік")
        room = Room.objects.create(name="Кімната 1", owner=owner)
        room.participants.add(participant)
        session = self.client.session
        session["room_members"] = {str(room.id): participant.id}
        session.save()

        response = self.client.post(
            f"/rooms/{room.id}/users/{participant.id}/rename/",
            {"nickname": "LiveNick"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        participant.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nickname"], "LiveNick")
        self.assertEqual(participant.name, "LiveNick")

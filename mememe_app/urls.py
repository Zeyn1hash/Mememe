from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("rooms/", views.room_list, name="room_list"),
    path("rooms/create/", views.create_room, name="create_room"),
    path("rooms/<int:room_id>/join/", views.join_room, name="join_room"),
    path("rooms/<int:room_id>/users/<int:user_id>/rename/", views.rename_user, name="rename_user"),
    path("rooms/<int:room_id>/leave/", views.leave_room, name="leave_room"),
    path("rooms/<int:room_id>/", views.room_detail, name="room_detail"),
]
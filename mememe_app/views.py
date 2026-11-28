from django.shortcuts import redirect, render
from .models import Room
from .models import User

def home(request):
    return render(request, 'home.html')


def room_list(request):
    rooms = Room.objects.all()
    return render(request, 'room_list.html', {'rooms': rooms})


def create_room(request):
    if request.method == "POST":
        owner, _ = User.objects.get_or_create(name="Гість")
        room_number = Room.objects.count() + 1
        Room.objects.create(name=f"Кімната {room_number}", owner=owner)
    return redirect("room_list")
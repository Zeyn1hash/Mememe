from django.shortcuts import render
from .models import Room

def home(request):
    return render(request, 'home.html')


def room_list(request):
    rooms = Room.objects.all()
    return render(request, 'room_list.html', {'rooms': rooms})
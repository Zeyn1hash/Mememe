from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
import secrets
from .models import Room
from .models import User


def random_nickname():
    return f"Гравець-{secrets.token_hex(3)}"


def room_member_mapping(request):
    return request.session.setdefault("room_members", {})


def remember_room_member(request, room_id, user_id):
    members = room_member_mapping(request)
    members[str(room_id)] = user_id
    request.session["room_members"] = members
    request.session["nickname"] = User.objects.filter(id=user_id).values_list("name", flat=True).first()

def home(request):
    rooms = Room.objects.all()
    return render(request, 'home.html', {
        'rooms': rooms,
        'nickname': request.session.get("nickname", ""),
    })


def room_list(request):
    rooms = Room.objects.all()
    return render(request, 'room_list.html', {'rooms': rooms})


def create_room(request):
    if request.method == "POST":
        nickname = request.POST.get("nickname", "").strip() or random_nickname()
        owner, _ = User.objects.get_or_create(name=nickname)
        room_number = Room.objects.count() + 1
        room = Room.objects.create(name=f"Кімната {room_number}", owner=owner)
        request.session["owner_room_id"] = room.id
        request.session["nickname"] = owner.name
        remember_room_member(request, room.id, owner.id)
    return redirect("room_list")


def join_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    nickname = request.POST.get("nickname", "").strip() if request.method == "POST" else ""
    nickname = nickname or request.session.get("nickname", "").strip() or random_nickname()
    participant, _ = User.objects.get_or_create(name=nickname)
    room.participants.add(participant)
    request.session["participant_id"] = participant.id
    remember_room_member(request, room.id, participant.id)

    return redirect("room_detail", room_id=room.id)


def room_detail(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    members = room_member_mapping(request)

    current_user_id = members.get(str(room.id))
    if current_user_id is None:
        if request.session.get("owner_room_id") == room.id:
            current_user_id = room.owner_id
            remember_room_member(request, room.id, room.owner_id)
        else:
            random_name = random_nickname()
            participant, _ = User.objects.get_or_create(name=random_name)
            room.participants.add(participant)
            remember_room_member(request, room.id, participant.id)
            current_user_id = participant.id

    current_user = User.objects.filter(id=current_user_id).first()
    if current_user and current_user.id == room.owner_id:
        current_user = None
    participants = list(room.participants.exclude(id=room.owner_id).distinct())
    is_owner = (
        request.session.get("owner_room_id") == room.id
        and current_user_id == room.owner_id
    )

    return render(request, "room_detail.html", {
        "room": room,
        "participants": participants,
        "current_user": current_user,
        "is_owner": is_owner,
    })


def rename_user(request, room_id, user_id):
    if request.method != "POST":
        return redirect("room_detail", room_id=room_id)

    room = get_object_or_404(Room, id=room_id)
    user = get_object_or_404(User, id=user_id)
    members = room_member_mapping(request)
    is_current_member = members.get(str(room.id)) == user.id
    is_owner = (
        request.session.get("owner_room_id") == room.id
        and room.owner_id == user.id
        and members.get(str(room.id)) == room.owner_id
    )

    if is_current_member or is_owner:
        nickname = request.POST.get("nickname", "").strip()
        if nickname:
            user.name = nickname[:24]
            user.save(update_fields=["name"])
            request.session["nickname"] = user.name
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"nickname": user.name})

    return redirect("room_detail", room_id=room.id)


def leave_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if request.method != "POST":
        return redirect("room_detail", room_id=room.id)

    members = room_member_mapping(request)
    user_id = members.pop(str(room.id), None)

    if user_id == room.owner_id:
        through = room.participants.through
        earliest_membership = (
            through.objects.filter(room_id=room.id)
            .exclude(user_id=room.owner_id)
            .order_by("id")
            .first()
        )

        if earliest_membership is not None:
            new_owner = User.objects.get(id=earliest_membership.user_id)
            room.participants.remove(new_owner)
            room.owner = new_owner
            room.save(update_fields=["owner"])
            members[str(room.id)] = new_owner.id
            request.session["owner_room_id"] = room.id
            request.session["nickname"] = new_owner.name
        else:
            room.delete()
            if request.session.get("owner_room_id") == room.id:
                request.session.pop("owner_room_id", None)
            request.session["room_members"] = members
            request.session.modified = True
            return redirect("home")
    elif user_id:
        user = User.objects.filter(id=user_id).first()
        if user:
            room.participants.remove(user)
            if not room.participants.exists():
                room.delete()

    request.session["room_members"] = members
    request.session.modified = True
    return redirect("home")
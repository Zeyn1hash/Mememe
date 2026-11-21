from django.db import models

# Create your models here.
class User(models.Model):
    name = models.CharField(max_length=100)
    if_owner=models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Room(models.Model):
    name = models.CharField(max_length=100)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_rooms')
    participants = models.ManyToManyField(User, related_name='rooms', blank=True)

    def __str__(self):
        return self.name
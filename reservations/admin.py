from django.contrib import admin
from .models import Item, Reservation, Category

admin.site.register(Item)
admin.site.register(Reservation)
admin.site.register(Category)
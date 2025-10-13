from django.contrib import admin
from .models import User, Flight

# Admin action to approve selected users
def approve_users(modeladmin, request, queryset):
    queryset.update(approval_status=True)  # Assuming approval_status is a BooleanField
approve_users.short_description = "Approve selected users"

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email', 'approval_status', 'is_staff', 'is_superuser')
    list_filter = ('approval_status', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email')
    actions = [approve_users]  # Add the action here

@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = ('id', 'airline', 'flight_number', 'origin', 'destination', 'departure_time', 'arrival_time', 'price', 'status')
    list_filter = ('airline', 'origin', 'destination', 'status')
    search_fields = ('flight_number', 'airline')

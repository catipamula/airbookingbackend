from django.contrib import admin
from .models import User, Flight


@admin.action(description="Approve selected users")
def approve_users(modeladmin, request, queryset):
<<<<<<< HEAD
=======
    """Bulk-approve selected users by setting approval_status='Approved'."""
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
    updated_count = queryset.update(approval_status='Approved')
    modeladmin.message_user(request, f"{updated_count} user(s) approved successfully.")


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
<<<<<<< HEAD

=======
    """Admin panel for managing user accounts."""
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
    list_display = ('id', 'username', 'email', 'approval_status', 'is_staff', 'is_superuser')
    list_filter = ('approval_status', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email')
    actions = [approve_users]  


@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
<<<<<<< HEAD
=======
    """Admin panel for managing flights."""
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
    list_display = (
        'id',
        'airline',
        'flight_number',
        'origin',
        'destination',
        'departure_time',
        'arrival_time',
        'price',
        'status'
    )
    list_filter = ('airline', 'origin', 'destination', 'status')
    search_fields = ('flight_number', 'airline')

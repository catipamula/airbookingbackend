from django.urls import path
from .views import AIFlightSearchView

urlpatterns = [
    path('search/', AIFlightSearchView.as_view(), name='ai-flight-search'),
]

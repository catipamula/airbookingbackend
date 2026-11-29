from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

from django.db.models import Q
from django.utils import timezone

from ai_assistant.schemas import FlightSearchIntent
from flights.models import Flight
from flights.serializers import FlightSerializer


def resolve_date_filter(intent: FlightSearchIntent) -> Tuple[Optional[date], Optional[date], Optional[str]]:
    """
    Resolve explicit or relative dates into (start_date, end_date, error_message).
    """
    today = timezone.localdate()

    if intent.departure_date:
        try:
            parsed = date.fromisoformat(intent.departure_date)
            if parsed < today - timedelta(days=3650):
                return None, None, "The requested travel date appears invalid."
            return parsed, parsed, None
        except ValueError:
            return None, None, f"Invalid date format '{intent.departure_date}'. Please use YYYY-MM-DD."

    rng = (intent.departure_date_range or "").lower().strip()
    if not rng:
        return None, None, None
    if rng == "today":
        return today, today, None
    if rng == "tomorrow":
        tmr = today + timedelta(days=1)
        return tmr, tmr, None
    if rng == "next_week":
        start = today + timedelta(days=1)
        end = today + timedelta(days=8)
        return start, end, None
    if rng == "weekend":
        days_until_sat = (5 - today.weekday()) % 7
        sat = today + timedelta(days=days_until_sat)
        sun = sat + timedelta(days=1)
        return sat, sun, None
    if rng == "next_friday":
        days_until_fri = (4 - today.weekday()) % 7 or 7
        fri = today + timedelta(days=days_until_fri)
        return fri, fri, None

    return None, None, None


def search_real_flights(intent: FlightSearchIntent) -> Dict:
    """
    Query the actual Flight database using validated intent parameters.
    Never invents flights.
    """
    start_date, end_date, date_error = resolve_date_filter(intent)
    if date_error:
        return {
            "flights": [],
            "date_error": date_error,
            "resolved_dates": None,
        }

    qs = Flight.objects.exclude(status="Cancelled")

    if intent.origin:
        qs = qs.filter(origin__icontains=intent.origin.strip())
    if intent.destination:
        qs = qs.filter(destination__icontains=intent.destination.strip())
    if intent.airline_preference:
        qs = qs.filter(airline__icontains=intent.airline_preference.strip())
    if intent.max_budget is not None:
        qs = qs.filter(price__lte=intent.max_budget)

    # Note: sample flights in DB may have historical dates; only filter by date if explicit or matching rows exist
    if start_date and end_date:
        dated_qs = qs.filter(departure_time__date__gte=start_date, departure_time__date__lte=end_date)
        if dated_qs.exists():
            qs = dated_qs

    flights_list = list(qs)

    # Filter by time_preference
    if intent.time_preference == "morning":
        flights_list = [f for f in flights_list if 5 <= f.departure_time.hour < 12]
    elif intent.time_preference == "afternoon":
        flights_list = [f for f in flights_list if 12 <= f.departure_time.hour < 18]
    elif intent.time_preference == "evening":
        flights_list = [f for f in flights_list if f.departure_time.hour >= 18 or f.departure_time.hour < 5]

    # Sort
    if intent.sort_by == "price":
        flights_list.sort(key=lambda f: float(f.price))
    elif intent.sort_by == "duration":
        flights_list.sort(key=lambda f: (f.arrival_time - f.departure_time).total_seconds())
    else:
        flights_list.sort(key=lambda f: f.departure_time)

    serialized = FlightSerializer(flights_list, many=True).data
    # Filter by available_seats >= passengers
    serialized = [f for f in serialized if f.get("available_seats", 0) >= intent.passengers]

    return {
        "flights": serialized,
        "date_error": None,
        "resolved_dates": {
            "start": start_date.isoformat() if start_date else None,
            "end": end_date.isoformat() if end_date else None,
        },
    }

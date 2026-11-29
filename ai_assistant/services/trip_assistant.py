from typing import Dict, List
from ai_assistant.schemas import FlightSearchIntent


def build_assistant_reply(
    intent: FlightSearchIntent,
    flights: List[Dict],
    date_error: str = None,
) -> Dict:
    """
    Generate a grounded, conversational explanation based strictly on real DB results.
    """
    if date_error:
        return {
            "message": date_error,
            "needs_clarification": True,
            "suggestions": ["Try searching for tomorrow", "Show cheapest available flights"],
        }

    if intent.intent == "clarification_needed" and intent.follow_up_question:
        return {
            "message": intent.follow_up_question,
            "needs_clarification": True,
            "suggestions": [
                "Cheapest flights from Mumbai to Delhi",
                "Morning flights from Bangalore to Chennai",
                "Business class flights",
            ],
        }

    if not flights:
        criteria_parts = []
        if intent.origin:
            criteria_parts.append(f"from {intent.origin}")
        if intent.destination:
            criteria_parts.append(f"to {intent.destination}")
        if intent.time_preference != "any":
            criteria_parts.append(f"in the {intent.time_preference}")
        if intent.max_budget is not None:
            criteria_parts.append(f"under ${intent.max_budget:,.0f}")
        criteria_str = " ".join(criteria_parts) if criteria_parts else "matching your criteria"

        return {
            "message": (
                f"I couldn't find any available flights {criteria_str}. "
                "Try widening your budget, removing the time-of-day filter, or exploring all routes."
            ),
            "needs_clarification": False,
            "suggestions": [
                "Show all available flights",
                "Cheapest flights",
                "Morning flights",
            ],
        }

    cheapest = min(flights, key=lambda f: float(f["price"]))
    fastest = min(
        flights,
        key=lambda f: f.get("departure_time", ""),
    )
    count = len(flights)
    route_note = ""
    if intent.origin and intent.destination:
        route_note = f" from {intent.origin} to {intent.destination}"
    elif intent.destination:
        route_note = f" to {intent.destination}"

    msg = (
        f"I found {count} real flight{'s' if count > 1 else ''}{route_note} for {intent.passengers} "
        f"passenger{'s' if intent.passengers > 1 else ''} ({intent.travel_class}). "
        f"The best value is {cheapest['airline']} {cheapest['flight_number']} "
        f"({cheapest['origin']} → {cheapest['destination']}) starting at ${float(cheapest['price']):,.2f} "
        f"with {cheapest.get('available_seats', 'seats')} seats available."
    )
    if intent.trip_type == "round_trip":
        msg += " Note: all listed flights are non-stop routes; you can select a flight below to continue to cabin seat selection."

    return {
        "message": msg,
        "needs_clarification": False,
        "recommended_flight_id": cheapest["id"],
        "earliest_flight_id": fastest["id"],
        "suggestions": [
            "Filter for Business class",
            "Show morning flights",
            "Sort by shortest duration",
        ],
    }

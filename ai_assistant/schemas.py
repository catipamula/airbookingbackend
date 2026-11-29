from typing import Literal, Optional
from pydantic import BaseModel, Field


class FlightSearchIntent(BaseModel):
    intent: Literal["flight_search", "trip_advice", "clarification_needed"] = "flight_search"
    origin: Optional[str] = Field(default=None, description="Departure city or airport if mentioned")
    destination: Optional[str] = Field(default=None, description="Arrival city or airport if mentioned")
    departure_date: Optional[str] = Field(default=None, description="Resolved YYYY-MM-DD date if explicit")
    departure_date_range: Optional[str] = Field(
        default=None,
        description="Relative date phrase such as today, tomorrow, next_week, weekend, or next_friday",
    )
    time_preference: Literal["morning", "afternoon", "evening", "any"] = "any"
    sort_by: Literal["price", "duration", "departure"] = "price"
    max_budget: Optional[float] = Field(default=None, ge=0, description="Maximum price budget if specified")
    airline_preference: Optional[str] = Field(default=None, description="Preferred airline if mentioned")
    passengers: int = Field(default=1, ge=1, le=9)
    travel_class: Literal["Economy", "Regular", "Business"] = "Economy"
    trip_type: Literal["one_way", "round_trip"] = "one_way"
    direct_only: bool = False
    follow_up_question: Optional[str] = Field(
        default=None,
        description="Clarifying question if key travel info is ambiguous or missing",
    )
    assistant_summary: str = Field(
        default="Searching matching flights for your request.",
        description="Short friendly summary of understood criteria",
    )

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from ai_assistant.services.flight_intent_service import search_real_flights
from ai_assistant.services.gemini_service import extract_flight_intent
from ai_assistant.services.trip_assistant import build_assistant_reply


class AIAssistantAnonThrottle(AnonRateThrottle):
    rate = "20/min"


class AIAssistantUserThrottle(UserRateThrottle):
    rate = "60/min"


class AIFlightSearchView(APIView):
    """
    Conversational AI flight search endpoint.
    Extracts structured search criteria via Gemini, queries real DB flights,
    and returns grounded recommendations.
    """

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AIAssistantAnonThrottle, AIAssistantUserThrottle]

    def post(self, request):
        query = str(request.data.get("query", "")).strip()
        history = request.data.get("history", [])

        if not query:
            return Response(
                {"error": "Please enter a travel query."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(query) > 500:
            return Response(
                {"error": "Query is too long (maximum 500 characters)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not isinstance(history, list):
            history = []

        intent, provider, warning = extract_flight_intent(query=query, history=history)
        search_result = search_real_flights(intent) if intent.intent != "clarification_needed" else {
            "flights": [],
            "date_error": None,
            "resolved_dates": None,
        }
        reply = build_assistant_reply(
            intent=intent,
            flights=search_result["flights"],
            date_error=search_result.get("date_error"),
        )

        return Response({
            "query": query,
            "provider": provider,
            "warning": warning,
            "parsed_intent": intent.model_dump(),
            "resolved_dates": search_result.get("resolved_dates"),
            "flights": search_result["flights"],
            "assistant": reply,
        })

from datetime import datetime, timezone as dt_tz
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from flights.models import Flight


class AIAssistantTests(APITestCase):
    def setUp(self):
        self.flight_morning = Flight.objects.create(
            airline='Air India',
            flight_number='AI201',
            origin='Hyderabad',
            destination='Mumbai',
            departure_time=datetime(2026, 12, 5, 8, 0, tzinfo=dt_tz.utc),
            arrival_time=datetime(2026, 12, 5, 9, 30, tzinfo=dt_tz.utc),
            price=Decimal('3500.00'),
            status='On Time',
        )
        self.flight_evening = Flight.objects.create(
            airline='IndiGo',
            flight_number='6E305',
            origin='Hyderabad',
            destination='Mumbai',
            departure_time=datetime(2026, 12, 5, 19, 30, tzinfo=dt_tz.utc),
            arrival_time=datetime(2026, 12, 5, 21, 0, tzinfo=dt_tz.utc),
            price=Decimal('6200.00'),
            status='On Time',
        )

    def test_empty_query_returns_400(self):
        res = self.client.post('/api/ai/search/', {'query': ''}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cheapest_morning_flight_search(self):
        res = self.client.post('/api/ai/search/', {
            'query': 'Find the cheapest morning flight from Hyderabad to Mumbai tomorrow'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['flights']), 1)
        self.assertEqual(res.data['flights'][0]['flight_number'], 'AI201')

    def test_budget_based_search(self):
        res = self.client.post('/api/ai/search/', {
            'query': 'Flights from Hyderabad to Mumbai under 4000'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['flights']), 1)
        self.assertEqual(res.data['flights'][0]['flight_number'], 'AI201')

    def test_no_available_flights_returns_helpful_message(self):
        res = self.client.post('/api/ai/search/', {
            'query': 'Flights from Hyderabad to Tokyo under 100'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['flights']), 0)
        self.assertIn("couldn't find", res.data['assistant']['message'].lower())

    def test_clarification_for_vague_query(self):
        res = self.client.post('/api/ai/search/', {'query': 'hello'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['assistant']['needs_clarification'])

    def test_invalid_date_handled_cleanly(self):
        res = self.client.post('/api/ai/search/', {
            'query': 'Flights from Hyderabad to Mumbai on 2026-99-99'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['flights']), 0)
        self.assertIn('invalid date', res.data['assistant']['message'].lower())

    @override_settings(GEMINI_API_KEY='test-key')
    @patch('google.genai.Client')
    def test_gemini_structured_output_and_failure_fallback(self, mock_client_cls):
        mock_client = MagicMock()
        mock_interaction = MagicMock()
        mock_interaction.output_text = (
            '{"intent":"flight_search","origin":"Hyderabad","destination":"Mumbai",'
            '"time_preference":"morning","sort_by":"price","passengers":1,'
            '"travel_class":"Economy","trip_type":"one_way","direct_only":true,'
            '"assistant_summary":"Morning flights from Hyderabad to Mumbai."}'
        )
        mock_client.interactions.create.return_value = mock_interaction
        mock_client_cls.return_value = mock_client

        res = self.client.post('/api/ai/search/', {
            'query': 'Direct morning flight from Hyderabad to Mumbai'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['provider'], 'gemini')
        self.assertEqual(len(res.data['flights']), 1)

        # Simulate Gemini API failure -> safe fallback
        mock_client.interactions.create.side_effect = RuntimeError('API error')
        res_fail = self.client.post('/api/ai/search/', {
            'query': 'Morning flight from Hyderabad to Mumbai'
        }, format='json')
        self.assertEqual(res_fail.status_code, status.HTTP_200_OK)
        self.assertEqual(res_fail.data['provider'], 'fallback_error')
        self.assertEqual(len(res_fail.data['flights']), 1)

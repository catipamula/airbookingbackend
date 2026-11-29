import logging
from django.conf import settings
from django.core.mail import EmailMessage

from .pdf_ticket_service import generate_flight_ticket_pdf

logger = logging.getLogger(__name__)


def send_booking_confirmation_email(booking) -> bool:
    """
    Send booking confirmation email with the PDF flight ticket attached
    using Django's configured SMTP settings.
    """
    recipient = booking.contact_email or getattr(booking.user, "email", "")
    if not recipient:
        return False

    try:
        flight = booking.flight
        pnr = f"AB{booking.id:06d}"
        seats = ", ".join(booking.seat_numbers) if booking.seat_numbers else "Assigned at check-in"

        subject = f"Booking Confirmed ({pnr}) - {flight.airline} {flight.flight_number}"
        body = (
            f"Hello {booking.user.username},\n\n"
            f"Your flight reservation is confirmed!\n\n"
            f"Booking Reference (PNR): {pnr}\n"
            f"Flight: {flight.airline} {flight.flight_number}\n"
            f"Route: {flight.origin} -> {flight.destination}\n"
            f"Departure: {flight.departure_time.strftime('%d %b %Y %I:%M %p')}\n"
            f"Class: {booking.seat_class}\n"
            f"Seats: {seats}\n"
            f"Total Paid: ${float(booking.amount_paid or 0):.2f}\n\n"
            f"Your E-Ticket / Flight Itinerary PDF is attached.\n\n"
            f"Thank you for flying with AirBooking!"
        )

        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )

        pdf_bytes = generate_flight_ticket_pdf(booking)
        email.attach(f"Flight_Ticket_BKG{booking.id}.pdf", pdf_bytes, "application/pdf")
        email.send(fail_silently=False)
        return True
    except Exception as exc:
        logger.warning("Failed to send booking confirmation email for booking %s: %s", booking.id, type(exc).__name__)
        return False

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from flights.models import default_seat_config

NAVY = colors.HexColor("#082B50")
BLUE = colors.HexColor("#1265A8")
SKY = colors.HexColor("#38A7E8")
LIGHT_BLUE = colors.HexColor("#EAF5FF")
BG_SUBTLE = colors.HexColor("#F6FAFE")
TEXT_PRIMARY = colors.HexColor("#14283D")
TEXT_SECONDARY = colors.HexColor("#718096")
SUCCESS = colors.HexColor("#15966A")
BORDER = colors.HexColor("#DCE8F5")


def _seat_position_label(seat_code: str, seat_config: dict) -> str:
    if not seat_code:
        return "Standard"
    col = "".join(ch for ch in str(seat_code).upper() if ch.isalpha())
    cols_left = seat_config.get("columns_left", ["A", "B", "C"])
    cols_right = seat_config.get("columns_right", ["D", "E", "F"])
    all_cols = cols_left + cols_right
    if col not in all_cols:
        return "Standard"
    idx = all_cols.index(col)
    if idx == 0 or idx == len(all_cols) - 1:
        return "Window"
    if idx == len(cols_left) - 1 or idx == len(cols_left):
        return "Aisle"
    return "Middle"


def generate_flight_ticket_pdf(booking) -> bytes:
    """
    Generate a genuine airline E-Ticket / Flight Itinerary PDF using ReportLab
    from the database Booking record.
    """
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    flight = booking.flight
    seat_cfg = flight.seat_config or default_seat_config()
    pnr = f"AB{booking.id:06d}"
    bkg_id = f"BKG{booking.id}"

    # --- Top Navy Header Banner ---
    header_h = 34 * mm
    c.setFillColor(NAVY)
    c.rect(0, height - header_h, width, header_h, fill=1, stroke=0)

    c.setFillColor(SKY)
    c.rect(0, height - header_h, width, 2 * mm, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(18 * mm, height - 15 * mm, "AIRBOOKING AVIATION")
    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#CFE3F7"))
    c.drawString(18 * mm, height - 21 * mm, "E-TICKET / FLIGHT ITINERARY")

    # Right side of header: PNR & Booking ID
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(width - 18 * mm, height - 14 * mm, f"PNR: {pnr}")
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#CFE3F7"))
    c.drawRightString(width - 18 * mm, height - 20 * mm, f"Booking ID: {bkg_id}")
    c.drawRightString(
        width - 18 * mm,
        height - 25.5 * mm,
        f"Issued: {booking.booking_date.strftime('%d %b %Y %H:%M UTC')}",
    )

    y = height - header_h - 12 * mm

    # --- Status & Flight Summary Strip ---
    c.setFillColor(LIGHT_BLUE)
    c.setStrokeColor(BORDER)
    c.roundRect(18 * mm, y - 42 * mm, width - 36 * mm, 42 * mm, 4 * mm, fill=1, stroke=1)

    c.setFillColor(BLUE)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(24 * mm, y - 8 * mm, f"{flight.airline.upper()}  •  FLIGHT {flight.flight_number}  •  {flight.aircraft_type}")

    c.setFillColor(SUCCESS)
    c.setFont("Helvetica-Bold", 9)
    c.drawRightString(width - 24 * mm, y - 8 * mm, f"STATUS: {booking.payment_status.upper()} ({flight.status})")

    # Departure & Arrival
    dep_dt = flight.departure_time
    arr_dt = flight.arrival_time
    duration_hrs = max(1, round((arr_dt - dep_dt).total_seconds() / 3600))

    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(24 * mm, y - 20 * mm, flight.origin)
    c.drawRightString(width - 24 * mm, y - 20 * mm, flight.destination)

    c.setFillColor(TEXT_PRIMARY)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(24 * mm, y - 27 * mm, dep_dt.strftime("%d %b %Y • %I:%M %p"))
    c.drawRightString(width - 24 * mm, y - 27 * mm, arr_dt.strftime("%d %b %Y • %I:%M %p"))

    # Center arrow & duration
    mid_x = width / 2
    c.setStrokeColor(BLUE)
    c.setLineWidth(1.5)
    c.line(mid_x - 26 * mm, y - 19 * mm, mid_x + 26 * mm, y - 19 * mm)
    c.setFillColor(BLUE)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(mid_x, y - 15.5 * mm, f"{duration_hrs}h • Non-stop")
    c.setFillColor(TEXT_SECONDARY)
    c.setFont("Helvetica", 8.5)
    c.drawString(24 * mm, y - 35 * mm, "Terminal / Gate: Assigned at Airport Check-in")
    c.drawRightString(width - 24 * mm, y - 35 * mm, f"Travel Class: {booking.seat_class}")

    y -= 52 * mm

    # --- Passenger & Seat Manifest ---
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(18 * mm, y, "PASSENGER & SEAT MANIFEST")
    y -= 5 * mm

    # Table Header
    c.setFillColor(NAVY)
    c.rect(18 * mm, y - 8 * mm, width - 36 * mm, 8 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(22 * mm, y - 5.5 * mm, "#")
    c.drawString(32 * mm, y - 5.5 * mm, "PASSENGER NAME")
    c.drawString(100 * mm, y - 5.5 * mm, "SEAT")
    c.drawString(122 * mm, y - 5.5 * mm, "POSITION")
    c.drawString(150 * mm, y - 5.5 * mm, "BAGGAGE")
    y -= 8 * mm

    names = booking.passenger_names or []
    seats = booking.seat_numbers or []
    baggage = "2 x 23kg + 7kg Cabin" if booking.seat_class == "Business" else "1 x 15kg + 7kg Cabin"

    row_count = max(booking.passenger_count, len(names), 1)
    for idx in range(row_count):
        pax_name = names[idx] if idx < len(names) and names[idx] else booking.user.get_full_name() or booking.user.username
        seat_code = seats[idx] if idx < len(seats) else "At Check-in"
        pos = _seat_position_label(seat_code, seat_cfg) if idx < len(seats) else "Standard"

        c.setFillColor(BG_SUBTLE if idx % 2 == 0 else colors.white)
        c.setStrokeColor(BORDER)
        c.rect(18 * mm, y - 8 * mm, width - 36 * mm, 8 * mm, fill=1, stroke=1)

        c.setFillColor(TEXT_PRIMARY)
        c.setFont("Helvetica", 8.5)
        c.drawString(22 * mm, y - 5.5 * mm, str(idx + 1))
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(32 * mm, y - 5.5 * mm, str(pax_name)[:34])
        c.setFillColor(BLUE)
        c.drawString(100 * mm, y - 5.5 * mm, str(seat_code))
        c.setFillColor(TEXT_PRIMARY)
        c.setFont("Helvetica", 8.5)
        c.drawString(122 * mm, y - 5.5 * mm, pos)
        c.drawString(150 * mm, y - 5.5 * mm, baggage)
        y -= 8 * mm

    y -= 12 * mm

    # --- Fare Breakdown & Payment Summary ---
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(18 * mm, y, "PAYMENT & FARE SUMMARY")
    y -= 5 * mm

    total_paid = float(booking.amount_paid if booking.amount_paid is not None else flight.price)
    subtotal_est = round(total_paid / 1.12, 2)
    taxes_est = round(total_paid - subtotal_est, 2)

    c.setFillColor(colors.white)
    c.setStrokeColor(BORDER)
    c.roundRect(18 * mm, y - 34 * mm, width - 36 * mm, 34 * mm, 3 * mm, fill=1, stroke=1)

    c.setFillColor(TEXT_SECONDARY)
    c.setFont("Helvetica", 9)
    c.drawString(24 * mm, y - 9 * mm, f"Fare & Cabin / Seat Charges ({row_count} pax, {booking.seat_class})")
    c.drawRightString(width - 24 * mm, y - 9 * mm, f"${subtotal_est:,.2f}")

    c.drawString(24 * mm, y - 16 * mm, "Taxes & Aviation Fees (12%)")
    c.drawRightString(width - 24 * mm, y - 16 * mm, f"${taxes_est:,.2f}")

    c.setStrokeColor(BORDER)
    c.line(24 * mm, y - 21 * mm, width - 24 * mm, y - 21 * mm)

    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(24 * mm, y - 28 * mm, f"Total Paid ({booking.payment_status})")
    c.setFillColor(SUCCESS)
    c.drawRightString(width - 24 * mm, y - 28 * mm, f"${total_paid:,.2f}")

    # --- Verification Reference & Disclaimer Footer ---
    c.setStrokeColor(BORDER)
    c.line(18 * mm, 30 * mm, width - 18 * mm, 30 * mm)
    c.setFillColor(TEXT_SECONDARY)
    c.setFont("Helvetica", 8)
    c.drawString(
        18 * mm,
        24 * mm,
        f"Verification Ref: {pnr} | Payment Intent: {booking.payment_intent_id or 'Verified'} | Contact: {booking.contact_email or booking.user.email}",
    )
    c.drawString(
        18 * mm,
        18 * mm,
        "Note: This document is a confirmed Flight Itinerary / E-Ticket receipt. Official boarding passes are issued at airport or online check-in.",
    )

    c.showPage()
    c.save()
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

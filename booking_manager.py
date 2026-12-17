from datetime import datetime, timedelta
from db_connection import get_connection
from route_service import calculate_route

TRAFFIC_BUFFER_MINUTES = 30
FARE_PER_KM = 60  # CityRide charges Rs. 60 for each road kilometre.


def _validate_booking_inputs(pickup, dropoff, date_text, time_text):
    """Validate locations and pickup date/time."""
    pickup = pickup.strip()
    dropoff = dropoff.strip()

    if not pickup or not dropoff:
        raise ValueError("Enter both pickup and drop-off locations.")

    if pickup.casefold() == dropoff.casefold():
        raise ValueError("Pickup and drop-off must be different.")

    try:
        start = datetime.strptime(
            date_text.strip() + " " + time_text.strip(),
            "%Y-%m-%d %H:%M"
        )
    except ValueError:
        raise ValueError("Use date YYYY-MM-DD and time HH:MM.")

    if start < datetime.now():
        raise ValueError("The booking date and time must be in the future.")

    return pickup, dropoff, start



def _select_fair_driver(cursor, journey_start, duration, traffic_buffer,
                        exclude_booking_id=None):
    """Choose an available driver with the fewest future assigned trips.

    A driver is unavailable when an existing confirmed/pending assigned trip
    overlaps the new trip, including the 30-minute traffic allowance.
    """
    new_end = journey_start + timedelta(minutes=duration + traffic_buffer)

    # Get every registered driver. Drivers with fewer future bookings are
    # preferred, but a driver with an overlapping trip is skipped.
    cursor.execute("""
        SELECT user_id, full_name
        FROM users
        WHERE role='driver'
        ORDER BY full_name, user_id
    """)
    drivers = cursor.fetchall()

    available_drivers = []
    now = datetime.now()

    for driver in drivers:
        # Read the driver's current assigned journeys.
        sql = """
            SELECT booking_id, journey_start, estimated_minutes, traffic_buffer
            FROM bookings
            WHERE driver_id=%s
              AND status IN ('Pending', 'Confirmed')
        """
        values = [driver['user_id']]

        if exclude_booking_id is not None:
            sql += " AND booking_id<>%s"
            values.append(exclude_booking_id)

        cursor.execute(sql, tuple(values))
        assigned_trips = cursor.fetchall()

        has_overlap = False
        upcoming_count = 0

        for trip in assigned_trips:
            old_start = trip['journey_start']
            old_end = old_start + timedelta(
                minutes=trip['estimated_minutes'] + trip['traffic_buffer']
            )

            # Two trips overlap if either one starts before the other ends.
            if journey_start < old_end and old_start < new_end:
                has_overlap = True
                break

            # Count future trips to balance the workload fairly.
            if old_start >= now:
                upcoming_count += 1

        if not has_overlap:
            available_drivers.append((upcoming_count, driver['full_name'].casefold(),
                                      driver['user_id'], driver['full_name']))

    # Sort by number of upcoming trips, then name for a predictable tie-break.
    available_drivers.sort()
    if not available_drivers:
        return None

    return available_drivers[0][2]


def prepare_booking_quote(pickup, dropoff, date_text, time_text):
    """Calculate and return a fare quote without creating a database booking.

    The customer can review this quote before deciding whether to continue.
    """
    pickup, dropoff, start = _validate_booking_inputs(
        pickup, dropoff, date_text, time_text
    )

    # Calculate the route once. The same values will be saved if accepted.
    route = calculate_route(pickup, dropoff)
    distance = route["distance_km"]
    duration = route["estimated_minutes"]
    fare = round(distance * FARE_PER_KM, 2)

    return {
        "pickup": pickup,
        "dropoff": dropoff,
        "journey_start": start,
        "distance_km": distance,
        "estimated_minutes": duration,
        "fare": fare
    }


def create_booking(customer_id, pickup, dropoff, date_text, time_text, route_quote=None):
    """Save an accepted fare quote, fairly assign a driver and create the booking."""
    connection = None
    cursor = None

    try:
        pickup, dropoff, start = _validate_booking_inputs(
            pickup, dropoff, date_text, time_text
        )

        # Use the exact quote the customer accepted. This avoids calculating
        # a different fare after the customer has already agreed to the price.
        if route_quote is None:
            route_quote = prepare_booking_quote(
                pickup, dropoff, date_text, time_text
            )

        # Read the saved route details from the accepted quote.
        duration = route_quote["estimated_minutes"]
        distance = route_quote["distance_km"]
        fare = route_quote["fare"]
        start = route_quote["journey_start"]
        pickup = route_quote["pickup"]
        dropoff = route_quote["dropoff"]

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Select the available driver who currently has the fewest upcoming trips.
        driver_id = _select_fair_driver(
            cursor, start, duration, TRAFFIC_BUFFER_MINUTES
        )

        if driver_id is None:
            booking_status = "Pending"
        else:
            booking_status = "Confirmed"

        cursor.execute("""
            INSERT INTO bookings
            (customer_id, driver_id, pickup, dropoff, journey_start,
             estimated_minutes, traffic_buffer, distance_km, fare, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            customer_id, driver_id, pickup, dropoff, start, duration,
            TRAFFIC_BUFFER_MINUTES, distance, fare, booking_status
        ))
        connection.commit()
        booking_id = cursor.lastrowid

        # Tell the customer whether a driver was assigned immediately.
        result_message = (
            f"Booking created successfully!\n"
            f"Booking ID: {booking_id}\n"
            f"Road distance: {distance} km\n"
            f"Estimated fare: Rs. {fare:.2f}\n"
            f"Estimated driving time: {duration} minutes\n"
            f"Traffic allowance: {TRAFFIC_BUFFER_MINUTES} minutes\n"
        )

        if driver_id is not None:
            cursor.execute(
                "SELECT full_name FROM users WHERE user_id=%s", (driver_id,)
            )
            driver = cursor.fetchone()
            result_message += (
                f"Driver assigned: {driver['full_name']}\n"
                "Your booking is confirmed."
            )
        else:
            result_message += (
                "No driver is currently available.\n"
                "Your booking is pending and can be assigned later."
            )

        return True, result_message

    except Exception as error:
        if connection:
            connection.rollback()
        return False, str(error)

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()



def assign_waiting_bookings():
    """Assign older pending bookings when a driver becomes available.

    This also updates pending bookings created before automatic assignment
    was added to CityRide, so existing records do not need to be recreated.
    """
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    assigned_count = 0

    try:
        cursor.execute("""
            SELECT booking_id, journey_start, estimated_minutes, traffic_buffer
            FROM bookings
            WHERE driver_id IS NULL
              AND status='Pending'
              AND journey_start >= NOW()
            ORDER BY journey_start, booking_id
        """)
        waiting_bookings = cursor.fetchall()

        for booking in waiting_bookings:
            driver_id = _select_fair_driver(
                cursor,
                booking['journey_start'],
                booking['estimated_minutes'],
                booking['traffic_buffer'],
                exclude_booking_id=booking['booking_id']
            )

            if driver_id is not None:
                cursor.execute("""
                    UPDATE bookings
                    SET driver_id=%s, status='Confirmed'
                    WHERE booking_id=%s
                      AND driver_id IS NULL
                      AND status='Pending'
                """, (driver_id, booking['booking_id']))
                if cursor.rowcount:
                    assigned_count += 1

        connection.commit()
        return assigned_count

    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def get_customer_bookings(customer_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT b.*, d.full_name AS driver_name
            FROM bookings b
            LEFT JOIN users d ON b.driver_id = d.user_id
            WHERE b.customer_id = %s
            ORDER BY b.journey_start DESC
        """, (customer_id,))
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def get_all_bookings():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT b.*, c.full_name AS customer_name,
                   d.full_name AS driver_name
            FROM bookings b
            JOIN users c ON b.customer_id = c.user_id
            LEFT JOIN users d ON b.driver_id = d.user_id
            ORDER BY b.journey_start DESC
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def update_booking(booking_id, customer_id, pickup, dropoff,
                   date_text, time_text):
    """Recalculate route and update an unassigned pending booking."""
    try:
        pickup, dropoff, start = _validate_booking_inputs(
            pickup, dropoff, date_text, time_text
        )
        route = calculate_route(pickup, dropoff)
        # Recalculate the fare whenever the customer changes the route.
        fare = round(route["distance_km"] * FARE_PER_KM, 2)

        connection = get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute("""
                UPDATE bookings
                SET pickup=%s, dropoff=%s, journey_start=%s,
                    estimated_minutes=%s, distance_km=%s, fare=%s,
                    traffic_buffer=%s
                WHERE booking_id=%s AND customer_id=%s
                  AND status='Pending' AND driver_id IS NULL
            """, (
                pickup, dropoff, start, route["estimated_minutes"],
                route["distance_km"], fare, TRAFFIC_BUFFER_MINUTES,
                booking_id, customer_id
            ))
            connection.commit()
            if cursor.rowcount:
                return True, (
                    f"Booking updated.\nDistance: {route['distance_km']} km\n"
                    f"Estimated fare: Rs. {fare:.2f}\n"
                    f"Estimated driving time: {route['estimated_minutes']} minutes."
                )
            return False, "Only unassigned pending bookings can be updated."
        finally:
            cursor.close()
            connection.close()

    except Exception as error:
        return False, str(error)


def cancel_booking(booking_id, customer_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("""
            UPDATE bookings SET status='Cancelled'
            WHERE booking_id=%s AND customer_id=%s
              AND status IN ('Pending', 'Confirmed')
        """, (booking_id, customer_id))
        connection.commit()
        if cursor.rowcount:
            return True, "Booking cancelled."
        return False, "Booking could not be cancelled."
    finally:
        cursor.close()
        connection.close()


def get_drivers():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT user_id, full_name, username, phone
            FROM users WHERE role='driver'
            ORDER BY full_name
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def assign_driver(booking_id, driver_id):
    """Assign a driver only when their reserved time has no overlap."""
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT journey_start, estimated_minutes, traffic_buffer, status
            FROM bookings WHERE booking_id=%s
        """, (booking_id,))
        booking = cursor.fetchone()

        if not booking:
            return False, "Booking not found."
        if booking["status"] in ("Cancelled", "Completed"):
            return False, "Cannot assign a driver to this booking."

        new_start = booking["journey_start"]
        new_end = new_start + timedelta(
            minutes=booking["estimated_minutes"] + booking["traffic_buffer"]
        )

        cursor.execute("""
            SELECT booking_id, journey_start, estimated_minutes, traffic_buffer
            FROM bookings
            WHERE driver_id=%s
              AND status IN ('Pending', 'Confirmed')
              AND booking_id<>%s
        """, (driver_id, booking_id))

        for other in cursor.fetchall():
            old_start = other["journey_start"]
            old_end = old_start + timedelta(
                minutes=other["estimated_minutes"] + other["traffic_buffer"]
            )

            if new_start < old_end and old_start < new_end:
                return False, (
                    f"Driver is unavailable because booking "
                    f"#{other['booking_id']} overlaps this time."
                )

        cursor.execute("""
            UPDATE bookings
            SET driver_id=%s, status='Confirmed'
            WHERE booking_id=%s
        """, (driver_id, booking_id))
        connection.commit()
        return True, "Driver assigned and booking confirmed."

    finally:
        cursor.close()
        connection.close()


def get_driver_trips(driver_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT b.*, c.full_name AS customer_name,
                   c.phone AS customer_phone
            FROM bookings b
            JOIN users c ON b.customer_id=c.user_id
            WHERE b.driver_id=%s
              AND b.status IN ('Confirmed', 'Pending')
            ORDER BY b.journey_start
        """, (driver_id,))
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

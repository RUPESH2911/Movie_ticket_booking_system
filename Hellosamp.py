
import sqlite3

def get_connection():
    return sqlite3.connect("cinema.db")

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # Create shows table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_name TEXT NOT NULL,
            show_date TEXT NOT NULL,
            show_time TEXT NOT NULL,
            total_seats INTEGER NOT NULL CHECK(total_seats > 0),
            price REAL NOT NULL
        )
    """)

    # Create bookings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            show_id INTEGER NOT NULL,
            customer_name TEXT NOT NULL,
            seats_booked INTEGER NOT NULL CHECK(seats_booked >= 1),
            FOREIGN KEY (show_id) REFERENCES shows(id)
        )
    """)

    conn.commit()
    conn.close()

def add_show(movie_name, show_date, show_time, total_seats, price):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO shows (movie_name, show_date, show_time, total_seats, price)
        VALUES (?, ?, ?, ?, ?)
    """, (movie_name, show_date, show_time, total_seats, price))
    conn.commit()
    conn.close()

def available_seats(show_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT total_seats FROM shows WHERE id = ?", (show_id,))
    show = cursor.fetchone()
    if not show:
        conn.close()
        return 0
    
    total_seats = show[0]

    cursor.execute("SELECT SUM(seats_booked) FROM bookings WHERE show_id = ?", (show_id,))
    booked_seats = cursor.fetchone()[0] or 0

    conn.close()
    return total_seats - booked_seats

def book_tickets(show_id, customer_name, seats):
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Check if show exists
    cursor.execute("SELECT movie_name, show_date, show_time, price FROM shows WHERE id = ?", (show_id,))
    show = cursor.fetchone()
    if not show:
        print(f"No show found with ID {show_id}")
        conn.close()
        return

    movie_name, show_date, show_time, price = show

    # 2. Check if seats input is at least 1
    if seats < 1:
        print("Seats must be at least 1")
        conn.close()
        return

    # Calculate current available seats
    avail = available_seats(show_id)

    # 3. Check housefull condition
    if avail == 0:
        print(f"Sorry, {movie_name} is housefull")
        conn.close()
        return

    # 4. Check if enough seats are free
    if seats > avail:
        print(f"Only {avail} seats available for {movie_name}")
        conn.close()
        return

    # Bonus: Check max 6 seats per customer per show across bookings
    cursor.execute("""
        SELECT SUM(seats_booked) FROM bookings 
        WHERE show_id = ? AND customer_name = ?
    """, (show_id, customer_name))
    already_booked = cursor.fetchone()[0] or 0
    if already_booked + seats > 6:
        max_more = 6 - already_booked
        print(f"{customer_name} can book only {max_more} more seats for {movie_name}")
        conn.close()
        return

    # If all checks pass, save booking
    cursor.execute("""
        INSERT INTO bookings (show_id, customer_name, seats_booked)
        VALUES (?, ?, ?)
    """, (show_id, customer_name, seats))
    conn.commit()
    conn.close()

    amount = seats * price
    print(f"Booking confirmed: {customer_name}, {seats} seats for {movie_name} on {show_date} at {show_time}. Amount: ₹{amount:.0f}")

def cancel_booking(booking_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT b.seats_booked, s.movie_name 
        FROM bookings b
        JOIN shows s ON b.show_id = s.id
        WHERE b.id = ?
    """, (booking_id,))
    booking = cursor.fetchone()

    if not booking:
        print(f"No booking found with ID {booking_id}")
        conn.close()
        return

    seats, movie_name = booking

    cursor.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    conn.commit()
    conn.close()

    print(f"Booking {booking_id} cancelled. {seats} seats released for {movie_name}")

def view_bookings(show_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT movie_name FROM shows WHERE id = ?", (show_id,))
    show = cursor.fetchone()
    if not show:
        print(f"No show found with ID {show_id}")
        conn.close()
        return

    movie_name = show[0]

    cursor.execute("""
        SELECT b.customer_name, b.seats_booked, (b.seats_booked * s.price) as amount
        FROM bookings b
        JOIN shows s ON b.show_id = s.id
        WHERE b.show_id = ?
    """, (show_id,))
    bookings = cursor.fetchall()
    conn.close()

    print(f"Bookings for {movie_name}:")
    for name, seats, amount in bookings:
        print(f"{name} - {seats} seats - ₹{amount:.0f}")

def revenue_report():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            s.movie_name,
            COALESCE(SUM(b.seats_booked), 0) AS total_seats,
            COALESCE(SUM(b.seats_booked * s.price), 0) AS total_revenue
        FROM shows s
        LEFT JOIN bookings b ON s.id = b.show_id
        GROUP BY s.id
        ORDER BY total_revenue DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    print("Revenue report:")
    grand_total = 0
    for movie, seats, revenue in rows:
        grand_total += revenue
        print(f"{movie:20} | {seats} seats | ₹{revenue:.0f}")
    
    print(f"Grand total          |         | ₹{grand_total:.0f}")


def menu():
    create_tables()
    while True:
        print("\n--- Movie Ticket Booking System ---")
        print("1. Add show")
        print("2. Book tickets")
        print("3. Cancel booking")
        print("4. Check available seats")
        print("5. View bookings for a show")
        print("6. Revenue report")
        print("7. Exit")

        choice = input("Enter choice (1-7): ").strip()

        if choice == "1":
            name = input("Movie Name: ")
            date = input("Show Date (YYYY-MM-DD): ")
            time = input("Show Time (HH:MM): ")
            seats = int(input("Total Seats: "))
            price = float(input("Ticket Price: "))
            add_show(name, date, time, seats, price)
        elif choice == "2":
            show_id = int(input("Show ID: "))
            name = input("Customer Name: ")
            seats = int(input("Seats to Book: "))
            book_tickets(show_id, name, seats)
        elif choice == "3":
            b_id = int(input("Booking ID to cancel: "))
            cancel_booking(b_id)
        elif choice == "4":
            show_id = int(input("Show ID: "))
            avail = available_seats(show_id)
            print(f"Available seats: {avail}")
        elif choice == "5":
            show_id = int(input("Show ID: "))
            view_bookings(show_id)
        elif choice == "6":
            revenue_report()
        elif choice == "7":
            print("Exiting...")
            break
        else:
            print("Invalid option. Please try again.")

if __name__ == "__main__":
    menu()



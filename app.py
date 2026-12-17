
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date
from functools import wraps

from config import Config
from db import get_db_connection

app = Flask(__name__)
app.config.from_object(Config)


# -------------------- DATABASE HELPER --------------------

def query_db(query, params=(), fetch="all", commit=False):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(query, params)

        if commit:
            connection.commit()
            return cursor.lastrowid

        if fetch == "one":
            return cursor.fetchone()

        return cursor.fetchall()

    except Exception:
        if commit:
            connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


# -------------------- LOGIN PROTECTION --------------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))

        if session.get("role") != "Admin":
            flash("Administrator access required.", "danger")
            return redirect(url_for("dashboard"))

        return function(*args, **kwargs)
    return wrapper


# -------------------- HOME --------------------

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# -------------------- REGISTRATION --------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if not name or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        if role not in ("Student", "Faculty"):
            flash("Invalid account role.", "danger")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)

        try:
            query_db(
                """INSERT INTO `USER`
                (Name, Email, Password_Hash, Role)
                VALUES (%s, %s, %s, %s)""",
                (name, email, password_hash, role),
                commit=True
            )

            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))

        except Exception as error:
            if getattr(error, "errno", None) == 1062:
                flash("This email is already registered.", "danger")
            else:
                app.logger.exception("Registration failed")
                flash("Registration failed. Please try again.", "danger")

    return render_template("register.html")


# -------------------- LOGIN --------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = query_db(
            """SELECT User_ID, Name, Email, Password_Hash, Role
            FROM `USER` WHERE Email = %s""",
            (email,),
            fetch="one"
        )

        if user and check_password_hash(user[3], password):
            session.clear()
            session["user_id"] = user[0]
            session["user_name"] = user[1]
            session["role"] = user[4]

            flash("Welcome to Smart Campus!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


# -------------------- LOGOUT --------------------

@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# -------------------- DASHBOARD --------------------

@app.route("/dashboard")
@login_required
def dashboard():

    room_count = query_db(
        "SELECT COUNT(*) FROM ROOM", fetch="one"
    )[0]

    resource_count = query_db(
        "SELECT COUNT(*) FROM `RESOURCE`", fetch="one"
    )[0]

    if session["role"] == "Admin":
        booking_count = query_db(
            "SELECT COUNT(*) FROM BOOKING", fetch="one"
        )[0]
    else:
        booking_count = query_db(
            "SELECT COUNT(*) FROM BOOKING WHERE User_ID = %s",
            (session["user_id"],), fetch="one"
        )[0]

    return render_template(
        "dashboard.html",
        user_name=session["user_name"],
        user_role=session["role"],
        room_count=room_count,
        resource_count=resource_count,
        booking_count=booking_count
    )


# -------------------- ROOMS --------------------

@app.route("/rooms", methods=["GET", "POST"])
@login_required
def rooms():

    if request.method == "POST":
        if session["role"] != "Admin":
            flash("Only administrators can add rooms.", "danger")
            return redirect(url_for("rooms"))

        try:
            query_db(
                """INSERT INTO ROOM
                (Room_Name, Room_Type, Capacity, Location)
                VALUES (%s, %s, %s, %s)""",
                (
                    request.form["room_name"].strip(),
                    request.form["room_type"],
                    int(request.form["capacity"]),
                    request.form["location"].strip()
                ),
                commit=True
            )
            flash("Room added successfully.", "success")

        except Exception:
            app.logger.exception("Room creation failed")
            flash("Could not add room. Check the entered details.", "danger")

        return redirect(url_for("rooms"))

    room_list = query_db(
        """SELECT Room_ID, Room_Name, Room_Type, Capacity, Location
        FROM ROOM ORDER BY Room_ID DESC"""
    )

    return render_template(
        "rooms.html",
        rooms=room_list,
        user_role=session["role"]
    )


# -------------------- RESOURCES --------------------

@app.route("/resources", methods=["GET", "POST"])
@login_required
def resources():

    if request.method == "POST":
        if session["role"] != "Admin":
            flash("Only administrators can add resources.", "danger")
            return redirect(url_for("resources"))

        try:
            query_db(
                """INSERT INTO `RESOURCE`
                (Resource_Name, Resource_Type, Status, Room_ID)
                VALUES (%s, %s, 'Available', %s)""",
                (
                    request.form["resource_name"].strip(),
                    request.form["resource_type"].strip(),
                    int(request.form["room_id"])
                ),
                commit=True
            )
            flash("Resource added successfully.", "success")

        except Exception:
            app.logger.exception("Resource creation failed")
            flash("Could not add resource.", "danger")

        return redirect(url_for("resources"))

    resource_list = query_db(
        """SELECT r.Resource_ID, r.Resource_Name,
        r.Resource_Type, r.Status, rm.Room_Name
        FROM `RESOURCE` r
        JOIN ROOM rm ON r.Room_ID = rm.Room_ID
        ORDER BY r.Resource_ID DESC"""
    )

    room_list = query_db(
        "SELECT Room_ID, Room_Name FROM ROOM"
    )

    return render_template(
        "resources.html",
        resources=resource_list,
        rooms=room_list,
        user_role=session["role"]
    )


# -------------------- BOOKINGS --------------------

@app.route("/bookings", methods=["GET", "POST"])
@login_required
def bookings():

    if request.method == "POST":
        target_type = request.form.get("target_type")
        room_id = request.form.get("room_id") if target_type == "Room" else None
        resource_id = request.form.get("resource_id") if target_type == "Resource" else None
        booking_date = request.form.get("booking_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")

        try:
            if target_type not in ("Room", "Resource"):
                raise ValueError("Invalid booking type.")

            target_id = room_id if target_type == "Room" else resource_id

            if not target_id:
                raise ValueError("Please select a room or resource.")

            if not booking_date or date.fromisoformat(booking_date) < date.today():
                raise ValueError("Choose today or a future booking date.")

            if not start_time or not end_time or start_time >= end_time:
                raise ValueError("End time must be later than start time.")

            # Prevent booking resources marked unavailable.
            if resource_id:
                resource = query_db(
                    """SELECT Status FROM `RESOURCE`
                    WHERE Resource_ID = %s""",
                    (resource_id,), fetch="one"
                )

                if not resource or resource[0] != "Available":
                    raise ValueError("This resource is not available for booking.")

            # Check overlapping pending or approved bookings.
            if room_id:
                overlap = query_db(
                    """SELECT Booking_ID FROM BOOKING
                    WHERE Room_ID = %s AND Booking_Date = %s
                    AND Booking_Status IN ('Pending', 'Approved')
                    AND Start_Time < %s AND End_Time > %s""",
                    (room_id, booking_date, end_time, start_time),
                    fetch="one"
                )
            else:
                overlap = query_db(
                    """SELECT Booking_ID FROM BOOKING
                    WHERE Resource_ID = %s AND Booking_Date = %s
                    AND Booking_Status IN ('Pending', 'Approved')
                    AND Start_Time < %s AND End_Time > %s""",
                    (resource_id, booking_date, end_time, start_time),
                    fetch="one"
                )

            if overlap:
                raise ValueError("This room or resource is already booked for that time.")

            query_db(
                """INSERT INTO BOOKING
                (User_ID, Room_ID, Resource_ID, Booking_Date,
                Start_Time, End_Time, Booking_Status)
                VALUES (%s, %s, %s, %s, %s, %s, 'Pending')""",
                (
                    session["user_id"], room_id, resource_id,
                    booking_date, start_time, end_time
                ),
                commit=True
            )

            flash("Booking request submitted successfully.", "success")

        except ValueError as error:
            flash(str(error), "danger")
        except Exception:
            app.logger.exception("Booking creation failed")
            flash("Could not submit booking. Please check the details.", "danger")

        return redirect(url_for("bookings"))

    room_list = query_db(
        "SELECT Room_ID, Room_Name FROM ROOM"
    )

    resource_list = query_db(
        """SELECT Resource_ID, Resource_Name
        FROM `RESOURCE` WHERE Status = 'Available'"""
    )

    if session["role"] == "Admin":
        booking_list = query_db(
            """SELECT b.Booking_ID,
            COALESCE(r.Room_Name, res.Resource_Name),
            b.Booking_Date, b.Start_Time, b.End_Time, b.Booking_Status
            FROM BOOKING b
            LEFT JOIN ROOM r ON b.Room_ID = r.Room_ID
            LEFT JOIN `RESOURCE` res ON b.Resource_ID = res.Resource_ID
            ORDER BY b.Booking_ID DESC"""
        )
    else:
        booking_list = query_db(
            """SELECT b.Booking_ID,
            COALESCE(r.Room_Name, res.Resource_Name),
            b.Booking_Date, b.Start_Time, b.End_Time, b.Booking_Status
            FROM BOOKING b
            LEFT JOIN ROOM r ON b.Room_ID = r.Room_ID
            LEFT JOIN `RESOURCE` res ON b.Resource_ID = res.Resource_ID
            WHERE b.User_ID = %s
            ORDER BY b.Booking_ID DESC""",
            (session["user_id"],)
        )

    return render_template(
        "bookings.html",
        rooms=room_list,
        resources=resource_list,
        bookings=booking_list,
        today=date.today().isoformat(),
        user_role=session["role"]
    )


# -------------------- UPDATE BOOKING --------------------

@app.route("/booking/update/<int:booking_id>", methods=["POST"])
@admin_required
def update_booking(booking_id):

    status = request.form.get("status")

    if status not in ("Approved", "Rejected"):
        flash("Invalid booking status.", "danger")
        return redirect(url_for("bookings"))

    try:
        query_db(
            """UPDATE BOOKING SET Booking_Status = %s
            WHERE Booking_ID = %s AND Booking_Status = 'Pending'""",
            (status, booking_id),
            commit=True
        )
        flash("Booking status updated.", "success")

    except Exception:
        app.logger.exception("Booking update failed")
        flash("Could not update booking.", "danger")

    return redirect(url_for("bookings"))


# -------------------- MAINTENANCE --------------------

@app.route("/maintenance", methods=["GET", "POST"])
@login_required
def maintenance():

    if request.method == "POST":
        target_type = request.form.get("target_type")
        room_id = request.form.get("room_id") if target_type == "Room" else None
        resource_id = request.form.get("resource_id") if target_type == "Resource" else None

        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "Medium")

        try:
            if target_type not in ("Room", "Resource"):
                raise ValueError("Invalid maintenance target.")

            if not (room_id or resource_id):
                raise ValueError("Please select a room or resource.")

            if not description:
                raise ValueError("Issue description is required.")

            if priority not in ("Low", "Medium", "High", "Critical"):
                raise ValueError("Invalid priority.")

            query_db(
                """INSERT INTO MAINTENANCE_TICKET
                (User_ID, Room_ID, Resource_ID, Issue_Description, Priority)
                VALUES (%s, %s, %s, %s, %s)""",
                (
                    session["user_id"], room_id, resource_id,
                    description, priority
                ),
                commit=True
            )

            if resource_id:
                query_db(
                    """UPDATE `RESOURCE` SET Status = 'Under Maintenance'
                    WHERE Resource_ID = %s""",
                    (resource_id,), commit=True
                )

            flash("Maintenance ticket submitted successfully.", "success")

        except ValueError as error:
            flash(str(error), "danger")
        except Exception:
            app.logger.exception("Maintenance submission failed")
            flash("Could not submit maintenance ticket.", "danger")

        return redirect(url_for("maintenance"))

    room_list = query_db(
        "SELECT Room_ID, Room_Name FROM ROOM"
    )

    resource_list = query_db(
        """SELECT Resource_ID, Resource_Name
        FROM `RESOURCE` WHERE Status != 'Retired'"""
    )

    if session["role"] == "Admin":
        ticket_list = query_db(
            """SELECT t.Ticket_ID,
            COALESCE(r.Room_Name, res.Resource_Name),
            t.Issue_Description, t.Priority, t.Ticket_Status
            FROM MAINTENANCE_TICKET t
            LEFT JOIN ROOM r ON t.Room_ID = r.Room_ID
            LEFT JOIN `RESOURCE` res ON t.Resource_ID = res.Resource_ID
            ORDER BY t.Ticket_ID DESC"""
        )
    else:
        ticket_list = query_db(
            """SELECT t.Ticket_ID,
            COALESCE(r.Room_Name, res.Resource_Name),
            t.Issue_Description, t.Priority, t.Ticket_Status
            FROM MAINTENANCE_TICKET t
            LEFT JOIN ROOM r ON t.Room_ID = r.Room_ID
            LEFT JOIN `RESOURCE` res ON t.Resource_ID = res.Resource_ID
            WHERE t.User_ID = %s
            ORDER BY t.Ticket_ID DESC""",
            (session["user_id"],)
        )

    return render_template(
        "maintenance.html",
        rooms=room_list,
        resources=resource_list,
        tickets=ticket_list,
        user_role=session["role"]
    )


# -------------------- UPDATE MAINTENANCE STATUS --------------------

@app.route("/ticket/update/<int:ticket_id>", methods=["POST"])
@admin_required
def update_ticket(ticket_id):

    status = request.form.get("status")

    if status not in ("Open", "In Progress", "Resolved"):
        flash("Invalid ticket status.", "danger")
        return redirect(url_for("maintenance"))

    try:
        query_db(
            """UPDATE MAINTENANCE_TICKET SET Ticket_Status = %s
            WHERE Ticket_ID = %s""",
            (status, ticket_id),
            commit=True
        )

        flash("Maintenance ticket updated.", "success")

    except Exception:
        app.logger.exception("Ticket update failed")
        flash("Could not update maintenance ticket.", "danger")

    return redirect(url_for("maintenance"))


# -------------------- RUN APPLICATION --------------------

if __name__ == "__main__":
    app.run(debug=True)

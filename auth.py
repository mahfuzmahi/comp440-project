import tkinter as tk
from tkinter import messagebox, ttk
from mysql.connector import Error, IntegrityError
import bcrypt

from database import get_connection, close_connection
from ui import make_label, add_field

# signup fields
SIGNUP_FIELDS = [
    ("username", "Username:"),
    ("password", "Password:"),
    ("confirm_password", "Confirm Password:"),
    ("first_name", "First Name:"),
    ("last_name", "Last Name:"),
    ("email", "Email:"),
    ("phone", "Phone:"),
]

def show_login_page(app):
    app.clear_window()

    make_label(app.container, "User Login", font=("Arial", 24, "bold")).pack(pady=(10, 30))

    # login form
    form = tk.Frame(app.container, bg="white")
    form.pack()

    app.login_username = add_field(form, 0, "Username:")
    app.login_password = add_field(form, 1, "Password:", show="*")

    ttk.Button(app.container, text="Login", width=20, command=lambda: login(app)).pack(pady=20)

    make_label(app.container, "Don't have an account?").pack()

    ttk.Button(app.container, text="Create Account", width=20, command=lambda: show_signup_page(app)).pack(pady=10)

def login(app):
    # get what the user entered
    username = app.login_username.get().strip()
    password = app.login_password.get()

    if not username or not password:
        messagebox.showwarning("Missing Information", "Please enter your username and password.")
        return

    # check login information
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # prevent SQL injection
        cursor.execute("SELECT * FROM user WHERE username = %s", (username,))
        user = cursor.fetchone()

        # check the password before logging in
        if user is not None and bcrypt.checkpw(password.encode("utf-8"), user["password"].encode("utf-8")):
            app.current_user = user
            app.show_home_page()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
    except Error as e:
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    except ValueError:
        messagebox.showerror("Login Failed", "Invalid username or password.")
    finally:
        # close connection
        close_connection(connection, cursor)

def show_signup_page(app):
    app.clear_window()

    make_label(app.container, "Create Account", font=("Arial", 22, "bold")).pack(pady=(0, 15))

    form = tk.Frame(app.container, bg="white")
    form.pack()

    app.signup_entries = {}

    # create each label and input box
    for row, (key, label_text) in enumerate(SIGNUP_FIELDS):
        make_label(form, label_text).grid(row=row, column=0, padx=10, pady=8, sticky="w")

        # hide password fields
        if key in ("password", "confirm_password"):
            entry = ttk.Entry(form, width=30, show="*")
        else:
            entry = ttk.Entry(form, width=30)

        entry.grid(row=row, column=1, padx=10, pady=8)
        app.signup_entries[key] = entry

    ttk.Button(app.container, text="Sign Up", width=20, command=lambda: register_user(app)).pack(pady=15)
    ttk.Button(app.container, text="Back to Login", width=20, command=app.show_login_page).pack()

# make sure that an email has a name before @ and a domain with a . with text on both sides.
def is_valid_email(email):
    domain = email.split("@")[-1]

    return not (
        email.count("@") != 1
        or email.startswith("@")
        or "." not in domain
        or domain.startswith(".")
        or domain.endswith(".")
        or ".." in email
        or any(char.isspace() for char in email)
        or any(not char.isalnum() and char not in ".-" for char in domain)
        or any(part.startswith("-") or part.endswith("-") for part in domain.split("."))
    )

def register_user(app):
    # get all signup information
    entries = app.signup_entries

    username = entries["username"].get().strip()
    password = entries["password"].get()
    confirm_password = entries["confirm_password"].get()
    first_name = entries["first_name"].get().strip()
    last_name = entries["last_name"].get().strip()
    email = entries["email"].get().strip()
    phone = entries["phone"].get().strip()

    if not all([username, password, confirm_password, first_name, last_name, email, phone]):
        messagebox.showwarning("Missing Information", "Please complete all fields.")
        return

    if len(username) > 50 or len(first_name) > 50 or len(last_name) > 50:
        messagebox.showerror("Input Error", "Usernames and names cannot exceed 50 characters.")
        return

    if len(email) > 100:
        messagebox.showerror("Input Error", "email address cannot exceed 100 characters.")
        return

    if password != confirm_password:
        messagebox.showerror("Password Error", "Passwords do not match.")
        return

    if len(password) < 12 or not password.strip():
        messagebox.showerror("Password Error", "Password must be at least 12 characters.")
        return

    # reject oversized passwords before hashing
    if len(password.encode("utf-8")) > 72:
        messagebox.showerror("Password Error", "Password is too long. Please use a shorter password.")
        return

    if not is_valid_email(email):
        messagebox.showerror("Email Error", "Please enter a valid email.")
        return

    if len(phone) != 10 or not phone.isdigit():
        messagebox.showerror("Phone Number Error", "Please enter a valid phone number.")
        return

    # hash the password before saving it
    hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    # database insertion
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        # prevent SQL injection
        cursor.execute(
            """
            INSERT INTO user (username, password, firstName, lastName, email, phone)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (username, hashed_password, first_name, last_name, email, phone),
        )

        # save changes
        connection.commit()

        # return to login
        messagebox.showinfo("Success", "Account created successfully!")
        app.show_login_page()

    except IntegrityError as err:
        # 1062 duplicate error
        if err.errno == 1062:
            error_string = str(err).lower()
            # check which key caused the error
            if "primary" in error_string:
                messagebox.showerror("Signup Failed", "This Username is already taken.")
            elif "email" in error_string:
                messagebox.showerror("Signup Failed", "This Email address is already registered.")
            elif "phone" in error_string:
                messagebox.showerror("Signup Failed", "This Phone number is already registered.")
            else:
                messagebox.showerror("Signup Failed", "Duplicate entry detected. Please use different information.")
        else:
            messagebox.showerror("Database Error", f"An error occurred: {err}")
    except Error as e:
        messagebox.showerror("Database Error", f"Failed to connect: {e}")
    finally:
        #close connection
        close_connection(connection, cursor)
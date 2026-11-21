import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from mysql.connector import Error
import bcrypt

from database import get_connection

def show_login_page(app):
    app.clear_window()

    title = tk.Label(app.container, text="User Login", font=("Arial", 24, "bold"), bg="white", fg="black")
    title.pack(pady=(10, 30))

    # login form
    form = tk.Frame(app.container, bg="white")
    form.pack()

    tk.Label(form, text="Username:", bg="white", fg="black").grid(row=0, column=0, padx=10, pady=10)

    app.login_username = ttk.Entry(form, width=30)
    app.login_username.grid(row=0, column=1, pady=10)

    tk.Label(form, text="Password:", bg="white", fg="black").grid(row=1, column=0, padx=10, pady=10)

    app.login_password = ttk.Entry(form, width=30, show="*")
    app.login_password.grid(row=1, column=1, pady=10)

    login_button = ttk.Button(app.container, text="Login", width=20, command=lambda: login(app))
    login_button.pack(pady=20)

    tk.Label(app.container, text="Don't have an account?", bg="white", fg="black").pack()

    signup_button = ttk.Button(app.container, text="Create Account", width=20, command=lambda: show_signup_page(app))
    signup_button.pack(pady=10)

    app.root.update_idletasks()

def login(app):
    # get what the user entered
    username = app.login_username.get().strip()
    password = app.login_password.get()

    if username == "" or password == "":
        messagebox.showwarning("Missing Information", "Please enter your username and password.")
        return

    # check login information
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # prevent SQL injection
        query = """
            SELECT * FROM user WHERE username = %s
        """

        values = (username,)
        cursor.execute(query, values)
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
        if 'connection' in locals() and connection.is_connected():
            if 'cursor' in locals():
                cursor.close()
            connection.close()

def show_signup_page(app):
    app.clear_window()

    tk.Label(app.container, text="Create Account", font=("Arial", 22, "bold"), bg="white", fg="black").pack(pady=(0, 15))

    form = tk.Frame(app.container, bg="white")
    form.pack()

    labels = ["Username:", "Password:", "Confirm Password:", "First Name:", "Last Name:", "Email:", "Phone:"]

    app.signup_entries = {}

    # create each label and input box
    for row, label_text in enumerate(labels):
        tk.Label(form, text=label_text, bg="white", fg="black").grid(row=row, column=0, padx=10, pady=8, sticky="w")

        # hide password fields
        if label_text == "Password:" or label_text == "Confirm Password:":
            entry = ttk.Entry(form, width=30, show="*")
        else:
            entry = ttk.Entry(form, width=30)

        entry.grid(row=row, column=1, padx=10, pady=8)
        app.signup_entries[label_text] = entry

    signup_button = ttk.Button(app.container, text="Sign Up", width=20, command=lambda: register_user(app))
    signup_button.pack(pady=15)

    back_button = ttk.Button(app.container, text="Back to Login", width=20, command=app.show_login_page)
    back_button.pack()

    app.root.update_idletasks()

def register_user(app):
    # get all signup information
    username = app.signup_entries["Username:"].get().strip()
    password = app.signup_entries["Password:"].get()
    confirm_password = app.signup_entries["Confirm Password:"].get()
    first_name = app.signup_entries["First Name:"].get().strip()
    last_name = app.signup_entries["Last Name:"].get().strip()
    email = app.signup_entries["Email:"].get().strip()
    phone = app.signup_entries["Phone:"].get().strip()

    if (username == "" or password == "" or confirm_password == "" or first_name == "" or last_name == "" or email == "" or phone == ""):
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

    # make sure that an email has a name before @ and a domain with a . with text on both sides.
    domain = email.split("@")[-1]

    if (
        email.count("@") != 1
        or email.startswith("@")
        or "." not in domain
        or domain.startswith(".")
        or domain.endswith(".")
        or ".." in email
        or any(char.isspace() for char in email)
        or any(not char.isalnum() and char not in ".-" for char in domain)
        or any(part.startswith("-") or part.endswith("-") for part in domain.split("."))
    ):
        messagebox.showerror("Email Error", "Please enter a valid email.")
        return

    if len(phone) != 10 or not phone.isdigit():
        messagebox.showerror("Phone Number Error", "Please enter a valid phone number.")
        return

    # hash the password before saving it
    hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    # database insertion
    try:
        connection = get_connection()
        cursor = connection.cursor()

        # prevent SQL injection
        query = """
            INSERT INTO user (username, password, firstName, lastName, email, phone)
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = (username, hashed_password, first_name, last_name, email, phone)

        # save changes
        cursor.execute(query, values)
        connection.commit()

        # return to login
        messagebox.showinfo("Success", "Account created successfully!")
        app.show_login_page()

    except mysql.connector.IntegrityError as err:
        # 1062 duplicate error
        if err.errno == 1062:
            error_string = str(err).lower()
            # check which key caused the error
            if 'primary' in error_string:
                messagebox.showerror("Signup Failed", "This Username is already taken.")
            elif 'email' in error_string:
                messagebox.showerror("Signup Failed", "This Email address is already registered.")
            elif 'phone' in error_string:
                messagebox.showerror("Signup Failed", "This Phone number is already registered.")
            else:
                messagebox.showerror("Signup Failed",  "Duplicate entry detected. Please use different information.")
        else:
            messagebox.showerror("Database Error", f"An error occurred: {err}")
    except Error as e:
        messagebox.showerror("Database Error", f"Failed to connect: {e}")
    finally:
        #close connection
        if 'connection' in locals() and connection.is_connected():
            if 'cursor' in locals():
                cursor.close()
            connection.close()
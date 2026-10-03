import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from mysql.connector import Error
import bcrypt

from config import db_config

# main gui class
class UserSystemApp:

    def __init__(self, root):
        self.root = root

        # store connection details
        self.db_config = db_config

        # basic window setup
        self.root.title("User Registration System")
        self.root.geometry("500x600")
        self.root.resizable(True, True)
        self.root.configure(bg="white")

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TButton", background="lightgray", foreground="black")
        style.configure("TEntry", fieldbackground="white", foreground="black", insertcolor="black", bordercolor="gray", lightcolor="white")
        style.map("TEntry", bordercolor=[("focus", "black")], lightcolor=[("focus", "white")])

        # container for each page
        self.container = tk.Frame(self.root, bg="white")
        self.container.pack(expand=True)

        self.show_login_page()

    def clear_window(self):
        # clears the current page
        for widget in self.container.winfo_children():
            widget.destroy()

    def show_login_page(self):
        self.clear_window()

        title = tk.Label(self.container, text="User Login", font=("Arial", 24, "bold"), bg="white", fg="black")
        title.pack(pady=(10, 30))

        # login form
        form = tk.Frame(self.container, bg="white")
        form.pack()

        tk.Label(form, text="Username:", bg="white", fg="black").grid(row=0, column=0, padx=10, pady=10)

        self.login_username = ttk.Entry(form, width=30)
        self.login_username.grid(row=0, column=1, pady=10)

        tk.Label(form, text="Password:", bg="white", fg="black").grid(row=1, column=0, padx=10, pady=10)

        self.login_password = ttk.Entry(form, width=30, show="*")
        self.login_password.grid(row=1, column=1, pady=10)

        login_button = ttk.Button(self.container, text="Login", width=20, command=self.login)
        login_button.pack(pady=20)

        tk.Label(self.container, text="Don't have an account?", bg="white", fg="black").pack()

        signup_button = ttk.Button(self.container, text="Create Account", width=20, command=self.show_signup_page)
        signup_button.pack(pady=10)

        self.root.update_idletasks()

    def login(self):
        # get what the user entered
        username = self.login_username.get().strip()
        password = self.login_password.get()

        if username == "" or password == "":
            messagebox.showwarning("Missing Information", "Please enter your username and password.")
            return

    def show_signup_page(self):
        self.clear_window()

        tk.Label(self.container, text="Create Account", font=("Arial", 22, "bold"), bg="white", fg="black").pack(pady=(0, 15))

        form = tk.Frame(self.container, bg="white")
        form.pack()

        labels = ["Username:", "Password:", "Confirm Password:", "First Name:", "Last Name:", "Email:", "Phone:"]

        self.signup_entries = {}

        # create each label and input box
        for row, label_text in enumerate(labels):
            tk.Label(form, text=label_text, bg="white", fg="black").grid(row=row, column=0, padx=10, pady=8, sticky="w")

            # hide password fields
            if label_text == "Password:" or label_text == "Confirm Password:":
                entry = ttk.Entry(form, width=30, show="*")
            else:
                entry = ttk.Entry(form, width=30)

            entry.grid(row=row, column=1, padx=10, pady=8)
            self.signup_entries[label_text] = entry

        signup_button = ttk.Button(self.container, text="Sign Up", width=20, command=self.register_user)
        signup_button.pack(pady=15)

        back_button = ttk.Button(self.container, text="Back to Login", width=20, command=self.show_login_page)
        back_button.pack()

        self.root.update_idletasks()

    def register_user(self):
        # get all signup information
        username = self.signup_entries["Username:"].get().strip()
        password = self.signup_entries["Password:"].get()
        confirm_password = self.signup_entries["Confirm Password:"].get()
        first_name = self.signup_entries["First Name:"].get().strip()
        last_name = self.signup_entries["Last Name:"].get().strip()
        email = self.signup_entries["Email:"].get().strip()
        phone = self.signup_entries["Phone:"].get().strip()

        if (username == "" or password == "" or confirm_password == "" or first_name == "" or last_name == "" or email == "" or phone == ""):
            messagebox.showwarning("Missing Information", "Please complete all fields.")
            return

        if password != confirm_password:
            messagebox.showerror("Password Error", "Passwords do not match.")
            return

        if len(password) < 12:
            messagebox.showerror("Password Error", "Password must be at least 12 characters.")
            return

        if "@" not in email:
            messagebox.showerror("Email Error", "Please enter a valid email.")
            return

        if len(phone) != 10:
            messagebox.showerror("Phone Number Error", "Please enter a valid phone number.")
            return

        # hash the password before saving it
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        # database insertion
        try:
            connection = mysql.connector.connect(**self.db_config)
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
            self.show_login_page()

        except mysql.connector.IntegrityError as err:
            # 1062 duplicate error
            if err.errno == 1062:
                messagebox.showerror("Signup Failed", "Username, Email, or Phone already exists. Please use different information.")
            else:
                messagebox.showerror("Database Error", f"An error occurred: {err}")
        except Error as e:
            messagebox.showerror("Database Error", f"Failed to connect: {e}")
        finally:
            #close connection
            if 'connection' in locals() and connection.is_connected():
                cursor.close()
                connection.close()


    def show_home_page(self, user):
        # show the page after a successful login
        self.clear_window()

        tk.Label(self.container, text="Welcome!", font=("Arial", 24, "bold"), bg="white", fg="black").pack(pady=(30, 20))
        tk.Label(self.container, text="Hello " + user["firstName"] + " " + user["lastName"], bg="white", fg="black").pack(pady=10)
        tk.Label(self.container, text="Username: " + user["username"], bg="white", fg="black").pack(pady=5)
        tk.Label(self.container, text="Email: " + user["email"], bg="white", fg="black").pack(pady=5)
        tk.Label(self.container, text="Phone: " + user["phone"], bg="white", fg="black").pack(pady=5)

        logout_button = ttk.Button(self.container, text="Logout", width=20, command=self.show_login_page)
        logout_button.pack(pady=30)

if __name__ == "__main__":
    root = tk.Tk()
    app = UserSystemApp(root)
    root.mainloop()
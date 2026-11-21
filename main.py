import tkinter as tk
from tkinter import ttk

from auth import show_login_page

# main gui class
class UserSystemApp:

    def __init__(self, root):
        self.root = root

        # store the logged in user
        self.current_user = None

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
        show_login_page(self)

    def show_home_page(self):
        # show the page after a successful login
        self.clear_window()

        user = self.current_user

        tk.Label(self.container, text="Welcome!", font=("Arial", 24, "bold"), bg="white", fg="black").pack(pady=(30, 20))
        tk.Label(self.container, text="Hello " + user["firstName"] + " " + user["lastName"], bg="white", fg="black").pack(pady=10)
        tk.Label(self.container, text="Username: " + user["username"], bg="white", fg="black").pack(pady=5)
        tk.Label(self.container, text="Email: " + user["email"], bg="white", fg="black").pack(pady=5)
        tk.Label(self.container, text="Phone: " + user["phone"], bg="white", fg="black").pack(pady=5)

        logout_button = ttk.Button(self.container, text="Logout", width=20, command=self.logout)
        logout_button.pack(pady=30)

    def logout(self):
        # clear the logged in user
        self.current_user = None
        self.show_login_page()

if __name__ == "__main__":
    root = tk.Tk()
    app = UserSystemApp(root)
    root.mainloop()
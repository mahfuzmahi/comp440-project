import tkinter as tk
from tkinter import ttk

from auth import show_login_page
from items import show_add_item_page, show_my_items_page
from categories import show_manage_categories_page, show_category_search_page
from reviews import show_reviews_page
from queries import show_queries_page
from ui import make_label

# main gui class
class UserSystemApp:

    def __init__(self, root):
        self.root = root

        # store the logged in user
        self.current_user = None

        # basic window setup
        self.root.title("User Registration System")
        self.root.geometry("500x650")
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

        make_label(self.container, "Welcome!", font=("Arial", 24, "bold")).pack(pady=(30, 20))
        make_label(self.container, f"Hello {user['firstName']} {user['lastName']}").pack(pady=10)
        make_label(self.container, f"Username: {user['username']}").pack(pady=5)
        make_label(self.container, f"Email: {user['email']}").pack(pady=5)
        make_label(self.container, f"Phone: {user['phone']}").pack(pady=5)

        # item management buttons
        ttk.Button(self.container, text="Add New Item", width=20, command=lambda: show_add_item_page(self)).pack(pady=10)
        ttk.Button(self.container, text="My Items", width=20, command=lambda: show_my_items_page(self)).pack(pady=10)

        # category buttons
        ttk.Button(self.container, text="Manage Categories", width=20, command=lambda: show_manage_categories_page(self)).pack(pady=10)
        ttk.Button(self.container, text="Search by Category", width=20, command=lambda: show_category_search_page(self)).pack(pady=10)

        # review button
        ttk.Button(self.container, text="Item Reviews", width=20, command=lambda: show_reviews_page(self)).pack(pady=10)

        # query button
        ttk.Button(self.container, text="Queries", width=20, command=lambda: show_queries_page(self)).pack(pady=10)

        ttk.Button(self.container, text="Logout", width=20, command=self.logout).pack(pady=30)

    def logout(self):
        # clear the logged in user
        self.current_user = None
        self.show_login_page()

if __name__ == "__main__":
    root = tk.Tk()
    app = UserSystemApp(root)
    root.mainloop()
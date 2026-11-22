import tkinter as tk
from tkinter import messagebox, ttk
from mysql.connector import Error
from decimal import Decimal, InvalidOperation
import re

from database import get_connection, rollback, close_connection
from ui import make_label, add_field, make_table

# max price
MAX_PRICE = Decimal("99999999.99")

# table columns
ITEM_COLUMNS = [
    ("itemID", "ID", 45),
    ("title", "Title", 115),
    ("price", "Price", 70),
    ("datePosted", "Date", 85),
    ("categories", "Categories", 125),
]

# check if the price is valid
def check_price(price_text):
    try:
        price = Decimal(price_text.strip())
        if price.is_finite() and 0 <= price <= MAX_PRICE and price == price.quantize(Decimal("0.01")):
            return price
    except (InvalidOperation, ValueError):
        pass

    messagebox.showerror("Price Error", "Please enter a valid price.")
    return None

# check if category name is valid
def check_category(category):
    if not re.fullmatch(r"[a-z]+", category) or len(category) > 50:
        messagebox.showerror("Category Error", "Each category must be one lowercase word.")
        return False
    return True

# check the categories
def parse_categories(categories_text):
    categories = []

    for word in categories_text.split(","):
        category = word.strip().lower()

        if not check_category(category):
            return None

        # avoid adding the same category twice
        if category not in categories:
            categories.append(category)
    return categories

# get the selected item
def get_selected_item_id(app):
    selected = app.items_tree.selection()

    if not selected:
        messagebox.showwarning("Select Item", "Please select an item first.")
        return None

    return app.items_tree.item(selected[0], "values")[0]

# show the page for adding a new item
def show_add_item_page(app):
    app.clear_window()

    make_label(app.container, "Add New Item", font=("Arial", 22, "bold")).pack(pady=(10, 20))

    form = tk.Frame(app.container, bg="white")
    form.pack()

    # create the item fields
    app.item_title = add_field(form, 0, "Title:")

    make_label(form, "Description:").grid(row=1, column=0, padx=10, pady=10)
    app.item_description = tk.Text(form, width=23, height=5)
    app.item_description.grid(row=1, column=1, pady=10)

    app.item_price = add_field(form, 2, "Price:")
    app.item_categories = add_field(form, 3, "Categories:")

    make_label(app.container, "Separate categories with commas (books,gaming)", fg="gray").pack(pady=5)

    ttk.Button(app.container, text="Add Item", width=20, command=lambda: add_item(app)).pack(pady=15)
    ttk.Button(app.container, text="Back to Home", width=20, command=app.show_home_page).pack(pady=5)

def add_item(app):
    # get the item information
    title = app.item_title.get().strip()
    description = app.item_description.get("1.0", "end-1c").strip()
    price_text = app.item_price.get().strip()
    categories_text = app.item_categories.get().strip()

    if not title or not description or not price_text or not categories_text:
        messagebox.showwarning("Missing Information", "Please complete all fields.")
        return

    if len(title) > 200:
        messagebox.showerror("Title Error", "Title cannot exceed 200 characters.")
        return

    price = check_price(price_text)
    if price is None:
        return

    categories = parse_categories(categories_text)
    if categories is None:
        return

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # add the new item
        cursor.execute(
            """
            INSERT INTO item (title, description, datePosted, price, seller)
            VALUES (%s, %s, CURRENT_DATE(), %s, %s)
            """,
            (title, description, price, app.current_user["username"]),
        )

        # get the item id that mysql created
        item_id = cursor.lastrowid

        # save the categories for the item
        for category in categories:
            cursor.execute("INSERT IGNORE INTO category (categoryName) VALUES (%s)", (category,))
            cursor.execute(
                "INSERT INTO item_category (itemID, categoryName) VALUES (%s, %s)",
                (item_id, category),
            )

        # save changes
        connection.commit()

        messagebox.showinfo("Success", "Item added successfully!")
        app.show_home_page()
    except Error as e:
        # undo the changes if something goes wrong
        rollback(connection)

        if "daily_post_count" in str(e).lower():
            messagebox.showerror("Daily Limit", "You can only post 2 items per calendar day.")
        else:
            messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

def show_my_items_page(app):
    app.clear_window()

    make_label(app.container, "My Items", font=("Arial", 22, "bold")).pack(pady=(10, 20))

    # table to show the user's items
    app.items_tree = make_table(app.container, ITEM_COLUMNS, height=10)

    # load the items from the database
    load_my_items(app)

    form = tk.Frame(app.container, bg="white")
    form.pack(pady=10)

    make_label(form, "New Price:").grid(row=0, column=0, padx=10)
    app.new_price = ttk.Entry(form, width=20)
    app.new_price.grid(row=0, column=1, padx=10)

    ttk.Button(app.container, text="Update Price", width=20, command=lambda: update_item_price(app)).pack(pady=8)
    ttk.Button(app.container, text="Delete Item", width=20, command=lambda: delete_item(app)).pack(pady=8)
    ttk.Button(app.container, text="Back to Home", width=20, command=app.show_home_page).pack(pady=8)

def load_my_items(app):
    # clear the table before loading items
    for row in app.items_tree.get_children():
        app.items_tree.delete(row)

    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # get items posted by the logged in user
        cursor.execute(
            """
            SELECT i.itemID, i.title, i.price, i.datePosted,
                   GROUP_CONCAT(ic.categoryName ORDER BY ic.categoryName SEPARATOR ', ') AS categories
            FROM item i
            LEFT JOIN item_category ic ON i.itemID = ic.itemID
            WHERE i.seller = %s
            GROUP BY i.itemID, i.title, i.price, i.datePosted
            ORDER BY i.itemID DESC
            """,
            (app.current_user["username"],),
        )

        # display each item in the table
        for item in cursor.fetchall():
            app.items_tree.insert("", "end", values=(
                item["itemID"], item["title"], item["price"], item["datePosted"], item["categories"]
            ))
    except Error as e:
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

def update_item_price(app):
    # get the selected item
    item_id = get_selected_item_id(app)
    if item_id is None:
        return

    price_text = app.new_price.get().strip()
    if not price_text:
        messagebox.showwarning("Missing Information", "Please enter a new price.")
        return

    price = check_price(price_text)
    if price is None:
        return

    username = app.current_user["username"]

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # update the price only if the user owns the item
        cursor.execute(
            "UPDATE item SET price = %s WHERE itemID = %s AND seller = %s",
            (price, item_id, username),
        )

        if cursor.rowcount == 0:
            # check if the item belongs to the user
            cursor.execute("SELECT itemID FROM item WHERE itemID = %s AND seller = %s", (item_id, username))

            if cursor.fetchone() is None:
                messagebox.showerror("Update Failed", "Item not found or you are not the seller.")
                connection.rollback()
                return

        # save changes
        connection.commit()

        messagebox.showinfo("Success", "Price updated successfully!")

        app.new_price.delete(0, "end")
        load_my_items(app)
    except Error as e:
        rollback(connection)
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

def delete_item(app):
    # get the selected item
    item_id = get_selected_item_id(app)
    if item_id is None:
        return

    # ask before deleting the item
    if not messagebox.askyesno("Delete Item", "Are you sure you want to delete this item?"):
        return

    connection = None
    cursor = None
    
    try:
        connection = get_connection()
        cursor = connection.cursor()

        # delete the item only if the user owns it
        cursor.execute(
            "DELETE FROM item WHERE itemID = %s AND seller = %s",
            (item_id, app.current_user["username"]),
        )

        if cursor.rowcount == 0:
            connection.rollback()
            messagebox.showerror("Delete Failed", "Item not found or you are not the seller.")
            return

        # save changes
        connection.commit()

        messagebox.showinfo("Success", "Item deleted successfully!")
        load_my_items(app)
    except Error as e:
        rollback(connection)
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)
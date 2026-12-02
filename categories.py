import tkinter as tk
from tkinter import messagebox, ttk
from mysql.connector import Error

from database import get_connection, rollback, close_connection
from ui import make_label, add_field, make_table, get_selected_item_id
from items import ITEM_COLUMNS, load_my_items
from validation import check_category, parse_categories

# columns for the search results table
RESULT_COLUMNS = [("itemID", "ID", 45), ("title", "Title", 115), ("description", "Description", 240), ("price", "Price", 70), ("datePosted", "Date", 85), ("seller", "Seller", 125)]

# check if the user owns the item
def is_item_owner(cursor, item_id, username):
    cursor.execute("SELECT seller FROM item WHERE itemID = %s FOR UPDATE", (item_id,))
    item = cursor.fetchone()
    return item is not None and item[0] == username

# show the page for managing item categories
def show_manage_categories_page(app):
    app.clear_window()

    make_label(app.container, "Manage Categories", font=("Arial", 22, "bold")).pack(pady=(10, 15))
    make_label(app.container, "Select one of your items:", fg="gray").pack(pady=5)

    # table to show the user's items
    app.items_tree = make_table(app.container, ITEM_COLUMNS, height=7)

    # load the user's items
    load_my_items(app)

    form = tk.Frame(app.container, bg="white")
    form.pack(pady=5)

    app.categories_to_add = add_field(form, 0, "Add Categories:")
    app.category_to_remove = add_field(form, 1, "Remove Category:")

    make_label(app.container, "Separate multiple categories with commas", fg="gray").pack(pady=5)

    ttk.Button(app.container, text="Add Categories", width=20, command=lambda: add_categories_to_item(app)).pack(pady=5)
    ttk.Button(app.container, text="Remove Category", width=20, command=lambda: remove_category_from_item(app)).pack(pady=5)
    ttk.Button(app.container, text="Back to Home", width=20, command=app.show_home_page).pack(pady=5)

# add categories to an existing item
def add_categories_to_item(app):
    item_id = get_selected_item_id(app.items_tree)
    if item_id is None:
        return

    categories_text = app.categories_to_add.get().strip()

    if not categories_text:
        messagebox.showwarning("Missing Information", "Please enter at least one category.")
        return

    categories = parse_categories(categories_text)
    if categories is None:
        return

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if not is_item_owner(cursor, item_id, app.current_user["username"]):
            rollback(connection)
            messagebox.showerror("Category Error", "Item not found or you are not the seller.")
            return

        # save the categories for the item
        for category in categories:
            cursor.execute("INSERT IGNORE INTO category (categoryName) VALUES (%s)", (category,))
            cursor.execute(
                "INSERT IGNORE INTO item_category (itemID, categoryName) VALUES (%s, %s)",
                (item_id, category),
            )

        # save changes
        connection.commit()

        messagebox.showinfo("Success", "Categories added successfully!")
        app.categories_to_add.delete(0, "end")
        load_my_items(app)
    except Error as e:
        # undo the changes if something goes wrong
        rollback(connection)
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

# remove a category from an existing item
def remove_category_from_item(app):
    item_id = get_selected_item_id(app.items_tree)
    if item_id is None:
        return

    category = app.category_to_remove.get().strip().lower()

    if not category:
        messagebox.showwarning("Missing Information", "Please enter a category to remove.")
        return

    if not check_category(category):
        return

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if not is_item_owner(cursor, item_id, app.current_user["username"]):
            rollback(connection)
            messagebox.showerror("Category Error", "Item not found or you are not the seller.")
            return

        # check if the item has this category
        cursor.execute(
            "SELECT 1 FROM item_category WHERE itemID = %s AND categoryName = %s",
            (item_id, category),
        )

        if cursor.fetchone() is None:
            rollback(connection)
            messagebox.showerror("Category Error", "This item does not have that category.")
            return

        # make sure the item keeps at least one category
        cursor.execute("SELECT COUNT(*) FROM item_category WHERE itemID = %s", (item_id,))

        if cursor.fetchone()[0] <= 1:
            rollback(connection)
            messagebox.showerror("Category Error", "An item must have at least one category.")
            return

        # remove the category from this item
        cursor.execute(
            "DELETE FROM item_category WHERE itemID = %s AND categoryName = %s",
            (item_id, category),
        )

        # save changes
        connection.commit()

        messagebox.showinfo("Success", "Category removed successfully!")
        app.category_to_remove.delete(0, "end")
        load_my_items(app)
    except Error as e:
        # undo the changes if something goes wrong
        rollback(connection)
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

# show the page for searching items by category
def show_category_search_page(app):
    app.clear_window()

    make_label(app.container, "Search by Category", font=("Arial", 22, "bold")).pack(pady=(10, 20))

    form = tk.Frame(app.container, bg="white")
    form.pack(pady=10)

    app.search_category = add_field(form, 0, "Category:")

    ttk.Button(app.container, text="Search", width=20, command=lambda: search_items_by_category(app)).pack(pady=10)

    # table to show matching items
    app.category_results_tree = make_table(app.container, RESULT_COLUMNS, height=10)

    ttk.Button(app.container, text="Back to Home", width=20, command=app.show_home_page).pack(pady=10)

# search for items that belong to a category
def search_items_by_category(app):
    category = app.search_category.get().strip().lower()

    if not category:
        messagebox.showwarning("Missing Information", "Please enter a category.")
        return

    if not check_category(category):
        return

    # clear the previous search results
    for row in app.category_results_tree.get_children():
        app.category_results_tree.delete(row)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # find all items in the selected category
        cursor.execute(
            """
            SELECT i.itemID, i.title, i.description, i.price, i.datePosted, i.seller
            FROM item i
            JOIN item_category ic ON i.itemID = ic.itemID
            WHERE ic.categoryName = %s
            ORDER BY i.itemID DESC
            """,
            (category,),
        )
        results = cursor.fetchall()

        # display the matching items
        for item in results:
            app.category_results_tree.insert("", "end", values=(
                item["itemID"], item["title"], item["description"], item["price"], item["datePosted"], item["seller"]
            ))

        if not results:
            messagebox.showinfo("No Results", "No items found in this category.")
    except Error as e:
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)
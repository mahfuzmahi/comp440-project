import tkinter as tk
from tkinter import messagebox, ttk
from mysql.connector import Error, IntegrityError

from database import get_connection, rollback, close_connection
from ui import make_label, make_table, make_text, get_selected_item_id

# rating options
RATINGS = ["Excellent", "Good", "Fair", "Poor"]

# columns for the items table
REVIEW_ITEM_COLUMNS = [("itemID", "ID", 45), ("title", "Title", 140), ("description", "Description", 240), ("seller", "Seller", 120), ("price", "Price", 80)]

# columns for the reviews table
REVIEW_COLUMNS = [("reviewer", "Reviewer", 100), ("rating", "Rating", 75), ("reviewText", "Comment", 170), ("reviewDate", "Date", 90)]

# show the page for reviewing items
def show_reviews_page(app):
    app.clear_window()

    make_label(app.container, "Item Reviews", font=("Arial", 22, "bold")).pack(pady=(10, 15))
    make_label(app.container, "Select an item to review:", fg="gray").pack(pady=5)

    # table to show available items
    app.review_items_tree = make_table(app.container, REVIEW_ITEM_COLUMNS, height=7)

    # load the items from the database
    load_review_items(app)

    form = tk.Frame(app.container, bg="white")
    form.pack(pady=5)

    # rating dropdown
    make_label(form, "Rating:").grid(row=0, column=0, padx=10, pady=10)
    app.review_rating = ttk.Combobox(form, values=RATINGS, state="readonly", width=28)
    app.review_rating.grid(row=0, column=1, pady=10)

    make_label(form, "Comment:").grid(row=1, column=0, padx=10, pady=10)
    app.review_text = make_text(form, height=4)
    app.review_text.grid(row=1, column=1, pady=10)

    ttk.Button(app.container, text="Submit Review", width=20, command=lambda: submit_review(app)).pack(pady=5)
    ttk.Button(app.container, text="View Item Reviews", width=20, command=lambda: show_item_reviews_page(app)).pack(pady=5)
    ttk.Button(app.container, text="Back to Home", width=20, command=app.show_home_page).pack(pady=5)

# load all items into the table
def load_review_items(app):
    # clear the table before loading items
    for row in app.review_items_tree.get_children():
        app.review_items_tree.delete(row)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # get all items
        cursor.execute(
            """
            SELECT itemID, title, description, seller, price
            FROM item
            ORDER BY itemID DESC
            """
        )

        # display the items
        for item in cursor.fetchall():
            app.review_items_tree.insert("", "end", values=(
                item["itemID"], item["title"], item["description"], item["seller"], item["price"]
            ))
    except Error as e:
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

# submit a review for the selected item
def submit_review(app):
    # get the selected item
    item_id = get_selected_item_id(app.review_items_tree)
    if item_id is None:
        return

    # get the review information
    rating = app.review_rating.get()
    review_text = app.review_text.get("1.0", "end-1c").strip()

    if not rating or not review_text:
        messagebox.showwarning("Missing Information", "Please complete all fields.")
        return

    # check the rating
    if rating not in RATINGS:
        messagebox.showerror("Rating Error", "Rating must be Excellent, Good, Fair, or Poor.")
        return

    username = app.current_user["username"]

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # check who posted the item
        cursor.execute("SELECT seller FROM item WHERE itemID = %s", (item_id,))
        item = cursor.fetchone()

        if item is None:
            messagebox.showerror("Review Error", "Item not found.")
            return

        # check if the user owns the item
        if item[0] == username:
            messagebox.showerror("Review Error", "You cannot review your own item.")
            return

        # check if the user already reviewed the item
        cursor.execute(
            "SELECT reviewID FROM review WHERE itemID = %s AND reviewer = %s",
            (item_id, username),
        )

        if cursor.fetchone() is not None:
            messagebox.showerror("Review Error", "You have already reviewed this item.")
            return

        # check the daily review limit
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM review
            WHERE reviewer = %s AND reviewDate = CURRENT_DATE()
            """,
            (username,),
        )

        if cursor.fetchone()[0] >= 2:
            messagebox.showerror("Daily Limit", "You can only submit 2 reviews per calendar day.")
            return

        # add the new review
        cursor.execute(
            """
            INSERT INTO review (itemID, reviewer, rating, reviewText, reviewDate)
            VALUES (%s, %s, %s, %s, CURRENT_DATE())
            """,
            (item_id, username, rating, review_text),
        )

        # save changes
        connection.commit()

        messagebox.showinfo("Success", "Review submitted successfully!")
        app.show_home_page()
    except IntegrityError as e:
        # undo the changes if something goes wrong
        rollback(connection)

        if e.errno == 1062:
            messagebox.showerror("Review Error", "You have already reviewed this item.")
        else:
            messagebox.showerror("Database Error", f"An error occurred: {e}")
    except Error as e:
        # undo the changes if something goes wrong
        rollback(connection)

        if "daily_review_count" in str(e).lower():
            messagebox.showerror("Daily Limit", "You can only submit 2 reviews per calendar day.")
        else:
            messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

# show reviews for the selected item
def show_item_reviews_page(app):
    # get the selected item
    item_id = get_selected_item_id(app.review_items_tree)
    if item_id is None:
        return

    app.clear_window()

    make_label(app.container, f"Reviews for Item {item_id}", font=("Arial", 22, "bold")).pack(pady=(10, 20))

    # table to show the item's reviews
    app.item_reviews_tree = make_table(app.container, REVIEW_COLUMNS, height=10)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # get all reviews for the item
        cursor.execute(
            """
            SELECT reviewer, rating, reviewText, reviewDate
            FROM review
            WHERE itemID = %s
            ORDER BY reviewID DESC
            """,
            (item_id,),
        )

        results = cursor.fetchall()

        # display the reviews
        for review in results:
            app.item_reviews_tree.insert("", "end", values=(
                review["reviewer"], review["rating"], review["reviewText"], review["reviewDate"]
            ))

        if not results:
            messagebox.showinfo("No Reviews", "This item has no reviews yet.")
    except Error as e:
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)

    ttk.Button(app.container, text="Back to Reviews", width=20, command=lambda: show_reviews_page(app)).pack(pady=10)
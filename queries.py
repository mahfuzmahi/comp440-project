import tkinter as tk
from tkinter import messagebox, ttk
from mysql.connector import Error
from datetime import date

from database import get_connection, close_connection
from ui import make_label, add_field, make_table
from validation import check_category

# titles for the six queries
QUERY_TITLES = {
    1: "Most Expensive Items by Category",
    2: "Users Posting in Two Categories",
    3: "Items with Excellent or Good Reviews",
    4: "Most Items Posted on a Date",
    5: "Users with Only Poor Reviews",
    6: "Users Whose Items Have No Poor Reviews",
}

# columns for each query result
QUERY_COLUMNS = {
    1: [
        ("categoryName", "Category", 105),
        ("itemID", "ID", 50),
        ("title", "Title", 180),
        ("price", "Price", 90),
    ],
    2: [
        ("username", "Username", 130),
        ("firstName", "First Name", 100),
        ("lastName", "Last Name", 100),
        ("datePosted", "Date", 100),
    ],
    3: [
        ("itemID", "ID", 60),
        ("title", "Title", 200),
        ("price", "Price", 100),
    ],
    4: [
        ("username", "Username", 125),
        ("firstName", "First Name", 105),
        ("lastName", "Last Name", 105),
        ("itemCount", "Items", 85),
    ],
    5: [
        ("username", "Username", 140),
        ("firstName", "First Name", 130),
        ("lastName", "Last Name", 130),
    ],
    6: [
        ("username", "Username", 140),
        ("firstName", "First Name", 130),
        ("lastName", "Last Name", 130),
    ],
}

# sql for each query
QUERY_SQL = {
    # find the most expensive items in each category
    1: """
        SELECT ic.categoryName, i.itemID, i.title, i.price
        FROM item_category ic
        JOIN item i ON ic.itemID = i.itemID
        WHERE i.price = (
            SELECT MAX(i2.price)
            FROM item_category ic2
            JOIN item i2 ON ic2.itemID = i2.itemID
            WHERE ic2.categoryName = ic.categoryName
        )
        ORDER BY ic.categoryName, i.itemID
    """,

    # find users who posted two different items on the same day
    2: """
        SELECT DISTINCT u.username, u.firstName, u.lastName, i1.datePosted
        FROM item i1
        JOIN item_category ic1 ON i1.itemID = ic1.itemID
        JOIN item i2 ON i1.seller = i2.seller
            AND i1.datePosted = i2.datePosted
            AND i1.itemID <> i2.itemID
        JOIN item_category ic2 ON i2.itemID = ic2.itemID
        JOIN user u ON i1.seller = u.username
        WHERE ic1.categoryName = %s
            AND ic2.categoryName = %s
        ORDER BY u.username, i1.datePosted
    """,

    # find the user's reviewed items with only excellent or good ratings
    3: """
        SELECT i.itemID, i.title, i.price
        FROM item i
        WHERE i.seller = %s
            AND EXISTS (
                SELECT 1
                FROM review r
                WHERE r.itemID = i.itemID
            )
            AND NOT EXISTS (
                SELECT 1
                FROM review r
                WHERE r.itemID = i.itemID
                    AND r.rating NOT IN ('Excellent', 'Good')
            )
        ORDER BY i.itemID DESC
    """,

    # find users who posted the most items on the selected date
    4: """
        SELECT u.username, u.firstName, u.lastName, COUNT(*) AS itemCount
        FROM item i
        JOIN user u ON i.seller = u.username
        WHERE i.datePosted = %s
        GROUP BY u.username, u.firstName, u.lastName
        HAVING COUNT(*) = (
            SELECT MAX(counts.itemCount)
            FROM (
                SELECT COUNT(*) AS itemCount
                FROM item
                WHERE datePosted = %s
                GROUP BY seller
            ) AS counts
        )
        ORDER BY u.username
    """,

    # find users who only submitted poor reviews
    5: """
        SELECT u.username, u.firstName, u.lastName
        FROM user u
        WHERE EXISTS (
            SELECT 1
            FROM review r
            WHERE r.reviewer = u.username
        )
        AND NOT EXISTS (
            SELECT 1
            FROM review r
            WHERE r.reviewer = u.username
                AND r.rating <> 'Poor'
        )
        ORDER BY u.username
    """,

    # find sellers whose items never received a poor review
    6: """
        SELECT DISTINCT u.username, u.firstName, u.lastName
        FROM user u
        JOIN item i ON i.seller = u.username
        WHERE NOT EXISTS (
            SELECT 1
            FROM item i2
            JOIN review r ON i2.itemID = r.itemID
            WHERE i2.seller = u.username
                AND r.rating = 'Poor'
        )
        ORDER BY u.username
    """,
}

# show the menu for the six queries
def show_queries_page(app):
    app.clear_window()

    make_label(app.container, "Queries", font=("Arial", 22, "bold")).pack(pady=(20, 25))

    # buttons for each query
    for number, title in QUERY_TITLES.items():
        ttk.Button(app.container, text=title, width=43, command=lambda n=number: show_query_page(app, n)).pack(pady=8)

    ttk.Button(app.container, text="Back to Home", width=20, command=app.show_home_page).pack(pady=25)

# show the selected query page
def show_query_page(app, query_number):
    app.clear_window()

    make_label(app.container, QUERY_TITLES[query_number], font=("Arial", 22, "bold")).pack(pady=10)

    # add input fields for queries that need them
    if query_number in (2, 3, 4):
        form = tk.Frame(app.container, bg="white")
        form.pack(pady=10)

        if query_number == 2:
            app.query_category_x = add_field(form, 0, "Category X:")
            app.query_category_y = add_field(form, 1, "Category Y:")
        elif query_number == 3:
            app.query_username = add_field(form, 0, "Username:")
        elif query_number == 4:
            app.query_date = add_field(form, 0, "Date (YYYY-MM-DD):")

        ttk.Button(app.container, text="Run Query", width=20, command=lambda: run_query(app, query_number)).pack(pady=10)

    # table to display the query results
    app.query_results_tree = make_table(app.container, QUERY_COLUMNS[query_number], height=10)

    ttk.Button(app.container, text="Back to Queries", width=20, command=lambda: show_queries_page(app)).pack(pady=10)

    # run queries that do not require user input
    if query_number in (1, 5, 6):
        run_query(app, query_number)

# get the values a query needs, or None if they are not valid
def get_query_params(app, query_number):
    if query_number == 2:
        category_x = app.query_category_x.get().strip().lower()
        category_y = app.query_category_y.get().strip().lower()

        if not category_x or not category_y:
            messagebox.showwarning("Missing Information", "Please enter both categories.")
            return None

        if not check_category(category_x) or not check_category(category_y):
            return None

        return (category_x, category_y)

    if query_number == 3:
        username = app.query_username.get().strip()

        if not username:
            messagebox.showwarning("Missing Information", "Please enter a username.")
            return None

        return (username,)

    if query_number == 4:
        date_text = app.query_date.get().strip()

        if not date_text:
            messagebox.showwarning("Missing Information", "Please enter a date.")
            return None

        # make sure the date is valid
        try:
            query_date = date.fromisoformat(date_text)

            if query_date.isoformat() != date_text:
                raise ValueError
        except ValueError:
            messagebox.showerror("Date Error", "Please enter a valid date (YYYY-MM-DD).")
            return None

        return (query_date, query_date)

    # queries 1, 5 and 6 have no inputs
    return ()

# run the selected sql query
def run_query(app, query_number):
    params = get_query_params(app, query_number)
    if params is None:
        return

    # clear the previous results
    for row in app.query_results_tree.get_children():
        app.query_results_tree.delete(row)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        if params:
            cursor.execute(QUERY_SQL[query_number], params)
        else:
            cursor.execute(QUERY_SQL[query_number])

        results = cursor.fetchall()

        # display the query results
        for result in results:
            values = tuple(result[col] for col, _, _ in QUERY_COLUMNS[query_number])
            app.query_results_tree.insert("", "end", values=values)

        if not results:
            messagebox.showinfo("No Results", "No matching results found.")
    except Error as e:
        messagebox.showerror("Database Error", f"An error occurred: {e}")
    finally:
        # close connection
        close_connection(connection, cursor)
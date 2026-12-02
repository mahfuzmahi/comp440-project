import tkinter as tk
from tkinter import messagebox, ttk

# create a label
def make_label(parent, text, **options):
    return tk.Label(parent, text=text, **{"bg": "white", "fg": "black", **options})

# create a label and input box
def add_field(form, row, text, **entry_options):
    make_label(form, text).grid(row=row, column=0, padx=10, pady=10)

    entry = ttk.Entry(form, width=30, **entry_options)
    entry.grid(row=row, column=1, pady=10)
    return entry

# create a multi-line text box that looks like the other input boxes
def make_text(parent, height):
    return tk.Text(
        parent, width=30, height=height, font="TkTextFont",
        bg="white", fg="black", insertbackground="black",
        relief="flat", highlightthickness=1,
        highlightbackground="gray", highlightcolor="black",
    )

# create a table with the columns
def make_table(parent, columns, height):
    column_ids = [col for col, _, _ in columns]
    tree = ttk.Treeview(parent, columns=column_ids, show="headings", height=height)

    for col, heading, width in columns:
        tree.heading(col, text=heading)
        tree.column(col, width=width)

    tree.pack(pady=10)
    return tree

# get the selected item
def get_selected_item_id(tree):
    selected = tree.selection()

    if not selected:
        messagebox.showwarning("Select Item", "Please select an item first.")
        return None
    return tree.item(selected[0], "values")[0]
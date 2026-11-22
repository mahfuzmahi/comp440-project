import tkinter as tk
from tkinter import ttk

# create a label
def make_label(parent, text, **options):
    return tk.Label(parent, text=text, **{"bg": "white", "fg": "black", **options})

# create a label and input box
def add_field(form, row, text, **entry_options):
    make_label(form, text).grid(row=row, column=0, padx=10, pady=10)

    entry = ttk.Entry(form, width=30, **entry_options)
    entry.grid(row=row, column=1, pady=10)
    return entry
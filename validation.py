from tkinter import messagebox
from decimal import Decimal, InvalidOperation
import re

# max price
MAX_PRICE = Decimal("99999999.99")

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
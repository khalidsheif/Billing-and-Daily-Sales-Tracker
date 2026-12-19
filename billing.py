# billing.py - menu, taking orders, calculating the bill, receipt, saving orders
import csv
import os
from datetime import datetime

# ---------------- SETTINGS (change these without touching the logic) ----------------
CURRENCY = "EGP"
TAX_RATE = 14        # tax percentage
SERVICE_RATE = 12    # service fee percentage
SALES_FILE = "sales.csv"

# Menu: item name -> price and category
MENU = {
    "Foul Plate":        {"price": 45,  "category": "Breakfast"},
    "Omelette":          {"price": 60,  "category": "Breakfast"},
    "Chicken Sandwich":  {"price": 95,  "category": "Lunch"},
    "Beef Burger":       {"price": 130, "category": "Lunch"},
    "Koshari":           {"price": 55,  "category": "Lunch"},
    "Grilled Chicken":   {"price": 160, "category": "Dinner"},
    "Pasta Alfredo":     {"price": 120, "category": "Dinner"},
    "Coffee":            {"price": 40,  "category": "Drinks"},
    "Fresh Orange Juice": {"price": 50, "category": "Drinks"},
    "Cheesecake":        {"price": 70,  "category": "Desserts"},
}

# Extra fees: to add a new fee, just add ONE line here.
# type "fixed"   -> a fixed amount of money
# type "percent" -> a percentage of the subtotal
EXTRA_FEES = {
    "Delivery":   {"type": "fixed",   "value": 20},
    "Packaging":  {"type": "fixed",   "value": 5},
    "Late-night": {"type": "percent", "value": 5},
}
# ------------------------------------------------------------------------------------


# Asks for a whole number between low and high and keeps asking until it is valid.
def ask_number(message, low, high):
    while True:
        text = input(message).strip()
        if not text.isdigit():
            print("  Please enter a number (digits only).")
            continue
        number = int(text)
        if number < low or number > high:
            print(f"  Please enter a number between {low} and {high}.")
            continue
        return number


# Prints the menu with a number next to each item so the cashier can pick by number.
def show_menu():
    print("\n----------------- MENU -----------------")
    number = 1
    for name in MENU:
        price = MENU[name]["price"]
        category = MENU[name]["category"]
        print(f"{number:>2}. {name:<20} {price:>6.2f} {CURRENCY}  [{category}]")
        number = number + 1
    print("----------------------------------------")


# Prints what is currently in the order (item, quantity, line total).
def show_current_order(order):
    if len(order) == 0:
        print("  (the order is empty)")
        return
    print("\n  Current order:")
    for name in order:
        line_total = MENU[name]["price"] * order[name]
        print(f"   {order[name]} x {name:<20} {line_total:>8.2f} {CURRENCY}")


# Asks for an item number and a quantity, then adds it to the order.
def add_item(order):
    show_menu()
    names = list(MENU.keys())
    choice = ask_number("Item number: ", 1, len(names))
    quantity = ask_number("Quantity (1-50): ", 1, 50)
    name = names[choice - 1]
    if name in order:
        order[name] = order[name] + quantity
    else:
        order[name] = quantity
    print(f"  Added {quantity} x {name}")


# Lets the cashier remove an item (or just some of its quantity) from the order.
def remove_item(order):
    if len(order) == 0:
        print("  Nothing to remove, the order is empty.")
        return
    names = list(order.keys())
    print()
    number = 1
    for name in names:
        print(f"  {number}. {order[name]} x {name}")
        number = number + 1
    choice = ask_number("Which item to remove (number): ", 1, len(names))
    name = names[choice - 1]
    how_many = ask_number(f"How many to remove (1-{order[name]}): ", 1, order[name])
    order[name] = order[name] - how_many
    if order[name] == 0:
        del order[name]
        print(f"  Removed {name} from the order.")
    else:
        print(f"  {name} quantity is now {order[name]}.")


# Runs the order loop. Returns a dictionary {item name: quantity} (empty if cancelled).
def take_order():
    order = {}
    while True:
        print("\n--- NEW ORDER ---")
        print("1) Add item   2) Remove item   3) View order   4) Finish   5) Cancel")
        choice = ask_number("Choose: ", 1, 5)
        if choice == 1:
            add_item(order)
        elif choice == 2:
            remove_item(order)
        elif choice == 3:
            show_current_order(order)
        elif choice == 4:
            if len(order) == 0:
                print("  The order is empty, add an item first (or choose 5 to cancel).")
            else:
                return order
        else:
            print("  Order cancelled.")
            return {}


# Describes a fee in words, for example "fixed 20.00 EGP" or "5% of subtotal".
def describe_fee(fee):
    if fee["type"] == "fixed":
        return f"{fee['value']:.2f} {CURRENCY}"
    return f"{fee['value']}% of subtotal"


# Shows the extra fees and lets the cashier pick which ones apply. Returns a list of fee names.
def choose_extra_fees():
    names = list(EXTRA_FEES.keys())
    if len(names) == 0:
        return []
    print("\nExtra fees:")
    number = 1
    for name in names:
        print(f"  {number}. {name} ({describe_fee(EXTRA_FEES[name])})")
        number = number + 1

    while True:
        text = input("Enter fee numbers separated by spaces (or press Enter for none): ").strip()
        if text == "":
            return []
        chosen = []
        all_valid = True
        for part in text.split():
            if not part.isdigit() or int(part) < 1 or int(part) > len(names):
                print(f"  '{part}' is not a valid fee number.")
                all_valid = False
                break
            fee_name = names[int(part) - 1]
            if fee_name not in chosen:
                chosen.append(fee_name)
        if all_valid:
            return chosen


# Calculates everything and returns the bill as a dictionary.
def calculate_bill(order, chosen_fees):
    subtotal = 0
    for name in order:
        subtotal = subtotal + MENU[name]["price"] * order[name]

    tax = subtotal * TAX_RATE / 100
    service = subtotal * SERVICE_RATE / 100

    fee_amounts = {}
    fees_total = 0
    for fee_name in chosen_fees:
        fee = EXTRA_FEES[fee_name]
        if fee["type"] == "fixed":
            amount = fee["value"]
        else:
            amount = subtotal * fee["value"] / 100
        fee_amounts[fee_name] = round(amount, 2)
        fees_total = fees_total + amount

    total = subtotal + tax + service + fees_total
    return {
        "order": order,
        "subtotal": round(subtotal, 2),
        "tax": round(tax, 2),
        "service": round(service, 2),
        "fees": fee_amounts,
        "total": round(total, 2),
    }


# Prints a clear receipt for the bill.
def print_receipt(bill):
    now = datetime.now()
    line = "=" * 46
    print("\n" + line)
    print("            PYTHON CAFE - RECEIPT")
    print(f"      {now.strftime('%Y-%m-%d  %H:%M')}")
    print(line)
    print(f"{'Item':<20}{'Qty':>4}{'Price':>9}{'Total':>11}")
    print("-" * 46)
    for name in bill["order"]:
        qty = bill["order"][name]
        price = MENU[name]["price"]
        print(f"{name:<20}{qty:>4}{price:>9.2f}{price * qty:>11.2f}")
    print("-" * 46)
    print(f"{'Subtotal':<33}{bill['subtotal']:>13.2f}")
    print(f"{'Tax (' + str(TAX_RATE) + '%)':<33}{bill['tax']:>13.2f}")
    print(f"{'Service (' + str(SERVICE_RATE) + '%)':<33}{bill['service']:>13.2f}")
    for fee_name in bill["fees"]:
        print(f"{fee_name:<33}{bill['fees'][fee_name]:>13.2f}")
    print(line)
    print(f"{'TOTAL (' + CURRENCY + ')':<33}{bill['total']:>13.2f}")
    print(line)
    print("         Thank you, see you again!\n")


# Saves one order as a row in sales.csv (date, time, items, quantities, total).
def save_order(bill, when=None):
    if when is None:
        when = datetime.now()
    names = []
    quantities = []
    for name in bill["order"]:
        names.append(name)
        quantities.append(str(bill["order"][name]))

    file_is_new = not os.path.exists(SALES_FILE)
    with open(SALES_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if file_is_new:
            writer.writerow(["date", "time", "items", "quantities", "total"])
        writer.writerow([
            when.strftime("%Y-%m-%d"),
            when.strftime("%H:%M"),
            ";".join(names),
            ";".join(quantities),
            f"{bill['total']:.2f}",
        ])

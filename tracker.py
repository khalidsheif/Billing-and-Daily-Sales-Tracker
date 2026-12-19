# tracker.py - reads sales.csv and shows reports
import csv
import os
from datetime import datetime
import billing

# Shifts: name -> (start, end). The owner can change or add shifts here. "24:00" means midnight.
SHIFTS = {
    "Morning": ("08:00", "16:00"),
    "Evening": ("16:00", "24:00"),
}

# Periods of the day used for the "most wanted meals" analysis: name -> (start hour, end hour).
# Night wraps around midnight (21:00 -> 05:00).
PERIODS = {
    "Morning":   (5, 12),
    "Afternoon": (12, 17),
    "Evening":   (17, 21),
    "Night":     (21, 5),
}


# Turns a time text like "14:30" into minutes since midnight (870).
def time_to_minutes(text):
    parts = text.split(":")
    return int(parts[0]) * 60 + int(parts[1])


# Reads sales.csv and returns a list of orders (each order is a dictionary). Bad rows are skipped.
def load_sales():
    orders = []
    if not os.path.exists(billing.SALES_FILE):
        return orders
    skipped = 0
    with open(billing.SALES_FILE, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            try:
                names = row["items"].split(";")
                quantities = row["quantities"].split(";")
                if len(names) != len(quantities):
                    raise ValueError("items and quantities do not match")
                items = {}
                for i in range(len(names)):
                    items[names[i]] = int(quantities[i])
                datetime.strptime(row["time"], "%H:%M")   # check the time is valid
                datetime.strptime(row["date"], "%Y-%m-%d")  # check the date is valid
                orders.append({
                    "date": row["date"],
                    "time": row["time"],
                    "items": items,
                    "total": float(row["total"]),
                })
            except (ValueError, KeyError, TypeError):
                skipped = skipped + 1
    if skipped > 0:
        print(f"(Warning: {skipped} bad row(s) in {billing.SALES_FILE} were skipped.)")
    return orders


# Returns the orders that happened on one date.
def filter_by_date(orders, date_text):
    result = []
    for order in orders:
        if order["date"] == date_text:
            result.append(order)
    return result


# Returns the orders that happened inside one shift (start included, end excluded).
def filter_by_shift(orders, shift_name):
    start = time_to_minutes(SHIFTS[shift_name][0])
    end = time_to_minutes(SHIFTS[shift_name][1])
    result = []
    for order in orders:
        minutes = time_to_minutes(order["time"])
        if minutes >= start and minutes < end:
            result.append(order)
    return result


# Asks the owner for a date. Pressing Enter uses today. Keeps asking until it is valid.
def ask_date(all_orders):
    dates_found = []
    for order in all_orders:
        if order["date"] not in dates_found:
            dates_found.append(order["date"])
    print("Dates that have sales: " + ", ".join(dates_found))
    today = datetime.now().strftime("%Y-%m-%d")
    while True:
        text = input(f"Date (YYYY-MM-DD, Enter for today {today}): ").strip()
        if text == "":
            return today
        try:
            datetime.strptime(text, "%Y-%m-%d")
            return text
        except ValueError:
            print("  Wrong format. Example: 2026-12-19")


# Prints number of orders, total sales and average order value.
def print_summary(orders, title):
    print(f"\n=== {title} ===")
    if len(orders) == 0:
        print("No orders found.")
        return
    total = 0
    for order in orders:
        total = total + order["total"]
    average = total / len(orders)
    print(f"Number of orders : {len(orders)}")
    print(f"Total sales      : {total:.2f} {billing.CURRENCY}")
    print(f"Average order    : {average:.2f} {billing.CURRENCY}")


# Returns the name of the period (Morning, Afternoon...) that an hour belongs to.
def get_period(hour):
    for name in PERIODS:
        start = PERIODS[name][0]
        end = PERIODS[name][1]
        if start < end:
            if hour >= start and hour < end:
                return name
        else:  # the period crosses midnight
            if hour >= start or hour < end:
                return name
    return "Other"


# Returns the top N items from a dictionary {item: count} as a list of (item, count).
def get_top_items(item_counts, how_many):
    counts_copy = dict(item_counts)
    top = []
    for i in range(how_many):
        if len(counts_copy) == 0:
            break
        best_name = ""
        best_count = 0
        for name in counts_copy:
            if counts_copy[name] > best_count:
                best_name = name
                best_count = counts_copy[name]
        top.append((best_name, best_count))
        del counts_copy[best_name]
    return top


# Shows the top 3 items per period of the day, and the busiest hour.
def analyse_meal_times(orders):
    print("\n=== Most wanted meals by time of day ===")
    if len(orders) == 0:
        print("No orders to analyse.")
        return

    period_counts = {}
    for name in PERIODS:
        period_counts[name] = {}
    orders_per_hour = {}

    for order in orders:
        hour = int(order["time"].split(":")[0])
        period = get_period(hour)
        if hour in orders_per_hour:
            orders_per_hour[hour] = orders_per_hour[hour] + 1
        else:
            orders_per_hour[hour] = 1
        for item in order["items"]:
            if item in period_counts[period]:
                period_counts[period][item] = period_counts[period][item] + order["items"][item]
            else:
                period_counts[period][item] = order["items"][item]

    for period in PERIODS:
        start = PERIODS[period][0]
        end = PERIODS[period][1]
        print(f"\n{period} ({start:02d}:00 - {end:02d}:00)")
        top = get_top_items(period_counts[period], 3)
        if len(top) == 0:
            print("  (no orders)")
        for item, count in top:
            print(f"  {item:<20} {count:>3}  {'#' * count}")

    busiest_hour = -1
    busiest_count = 0
    for hour in range(24):
        if hour in orders_per_hour and orders_per_hour[hour] > busiest_count:
            busiest_hour = hour
            busiest_count = orders_per_hour[hour]
    print(f"\nBusiest hour: {busiest_hour:02d}:00 - {busiest_hour:02d}:59 ({busiest_count} orders)")
    print("\nOrders per hour:")
    for hour in range(24):
        if hour in orders_per_hour:
            print(f"  {hour:02d}:00  {'#' * orders_per_hour[hour]} {orders_per_hour[hour]}")


# Main report: choose a date, then the whole day or a shift, then show the numbers.
def sales_report():
    all_orders = load_sales()
    if len(all_orders) == 0:
        print("\nNo sales saved yet. Make an order first.")
        return

    date_text = ask_date(all_orders)
    day_orders = filter_by_date(all_orders, date_text)

    shift_names = list(SHIFTS.keys())
    print("\nView sales for:")
    print("  1. The whole day")
    number = 2
    for name in shift_names:
        print(f"  {number}. {name} shift ({SHIFTS[name][0]} - {SHIFTS[name][1]})")
        number = number + 1
    choice = billing.ask_number("Choose: ", 1, len(shift_names) + 1)

    if choice == 1:
        print_summary(day_orders, f"Whole day {date_text}")
    else:
        shift_name = shift_names[choice - 2]
        shift_orders = filter_by_shift(day_orders, shift_name)
        print_summary(shift_orders, f"{shift_name} shift {date_text}")

    analyse_meal_times(day_orders)

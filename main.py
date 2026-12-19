# main.py - run this file to start the program
import billing
import tracker


# Takes an order, shows the receipt, and saves it.
def new_order():
    order = billing.take_order()
    if len(order) == 0:
        print("No order was made.")
        return
    chosen_fees = billing.choose_extra_fees()
    bill = billing.calculate_bill(order, chosen_fees)
    billing.print_receipt(bill)
    billing.save_order(bill)
    print(f"(Order saved to {billing.SALES_FILE})")


# Shows the main menu in a loop until the user chooses Exit.
def main():
    while True:
        print("\n========== CAFE SYSTEM ==========")
        print("1) New order")
        print("2) View sales report")
        print("3) Exit")
        choice = billing.ask_number("Choose: ", 1, 3)
        if choice == 1:
            new_order()
        elif choice == 2:
            tracker.sales_report()
        else:
            print("Goodbye!")
            break


main()

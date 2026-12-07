
from app.member.menu import member_menu
from app.trainer.menu import trainer_menu
from app.admin.menu import admin_menu


def main_menu():

    while True:
        print("\n================================")
        print("   HEALTH AND FITNESS CLUB")
        print("       MANAGEMENT SYSTEM")
        print("================================")
        print("1. Member")
        print("2. Trainer")
        print("3. Admin")
        print("0. Exit")

        choice = input("Enter choice: ").strip()

        if choice == "1":
            member_menu()

        elif choice == "2":
            trainer_menu()

        elif choice == "3":
            admin_menu()

        elif choice == "0":
            print("Thank you for using the system!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main_menu()

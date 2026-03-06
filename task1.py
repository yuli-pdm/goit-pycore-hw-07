from __future__ import annotations

from collections import UserDict
from datetime import datetime, date, timedelta
from typing import Callable


# -------------------------
# Fields
# -------------------------
class Field:
    def __init__(self, value: str):
        self.value = value

    def __str__(self) -> str:
        return str(self.value)


class Name(Field):
    pass


class Phone(Field):
    def __init__(self, value: str):
        if not (value.isdigit() and len(value) == 10):
            raise ValueError("Phone number must contain exactly 10 digits.")
        super().__init__(value)


class Birthday(Field):
    """
    Stores birthday as datetime.date
    Input format: DD.MM.YYYY
    """
    def __init__(self, value: str):
        try:
            dt = datetime.strptime(value, "%d.%m.%Y").date()
        except ValueError as exc:
            raise ValueError("Invalid date format. Use DD.MM.YYYY") from exc

        super().__init__(dt)

    def __str__(self) -> str:
        # value is date
        return self.value.strftime("%d.%m.%Y")


# -------------------------
# Record & AddressBook
# -------------------------
class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones: list[Phone] = []
        self.birthday: Birthday | None = None

    def add_phone(self, phone: str) -> None:
        self.phones.append(Phone(phone))

    def remove_phone(self, phone: str) -> None:
        for p in self.phones:
            if p.value == phone:
                self.phones.remove(p)
                return
        raise ValueError("Phone not found.")

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        for i, p in enumerate(self.phones):
            if p.value == old_phone:
                self.phones[i] = Phone(new_phone)
                return
        raise ValueError("Phone not found.")

    def find_phone(self, phone: str) -> str:
        for p in self.phones:
            if p.value == phone:
                return p.value
        raise ValueError("Phone not found.")

    def add_birthday(self, birthday: str) -> None:
        self.birthday = Birthday(birthday)

    def __str__(self) -> str:
        phones_str = "; ".join(p.value for p in self.phones) if self.phones else "-"
        bday_str = str(self.birthday) if self.birthday else "-"
        return f"Contact name: {self.name.value}, phones: {phones_str}, birthday: {bday_str}"


class AddressBook(UserDict):
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    def find(self, name: str) -> Record | None:
        return self.data.get(name)

    def delete(self, name: str) -> None:
        if name not in self.data:
            raise KeyError("Record not found.")
        del self.data[name]

    def get_upcoming_birthdays(self) -> list[dict[str, str]]:
        """
        Returns list of dicts like:
        [{"name": "John", "congratulation_date": "2026-03-09"}, ...]
        Logic:
        - look at the next 7 days (including today)
        - if birthday falls on Sat/Sun -> congratulate on Monday
        """
        today = date.today()
        end_date = today + timedelta(days=7)

        result: list[dict[str, str]] = []

        for record in self.data.values():
            if record.birthday is None:
                continue

            bday: date = record.birthday.value  # stored as date
            # next birthday in current year
            try:
                next_bday = bday.replace(year=today.year)
            except ValueError:
                # якщо 29.02 у невисокосному році
                next_bday = date(today.year, 3, 1)

            # if already passed this year -> take next year
            if next_bday < today:
                try:
                    next_bday = next_bday.replace(year=today.year + 1)
                except ValueError:
                    next_bday = date(today.year + 1, 3, 1)

            # check within next 7 days
            if today <= next_bday <= end_date:
                congrat_date = next_bday

                # переносимо з вихідних на понеділок
                if congrat_date.weekday() == 5:      # Saturday
                    congrat_date += timedelta(days=2)
                elif congrat_date.weekday() == 6:    # Sunday
                    congrat_date += timedelta(days=1)

                result.append({
                    "name": record.name.value,
                    "congratulation_date": congrat_date.isoformat()
                })

        # optional: sort by date
        result.sort(key=lambda x: x["congratulation_date"])
        return result


# -------------------------
# Decorator
# -------------------------
def input_error(func: Callable) -> Callable:
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)

        except ValueError as e:
            # якщо це формат дати — дамо дуже конкретне повідомлення
            if "Invalid date format" in str(e):
                return "Invalid date format. Use DD.MM.YYYY"
            # загальний кейс для add/change та ін.
            return "Give me name and phone please."

        except IndexError:
            return "Enter user name."

        except KeyError:
            return "Contact not found."

    return inner


# -------------------------
# Parsing
# -------------------------
def parse_input(user_input: str) -> tuple[str, list[str]]:
    user_input = user_input.strip()
    if not user_input:
        return "", []
    parts = user_input.split()
    return parts[0].lower(), parts[1:]


# -------------------------
# Handlers
# -------------------------
@input_error
def add_contact(args: list[str], book: AddressBook) -> str:
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."

    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."

    if phone:
        record.add_phone(phone)

    return message


@input_error
def change_contact(args: list[str], book: AddressBook) -> str:
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError
    record.edit_phone(old_phone, new_phone)
    return "Contact updated."


@input_error
def show_phone(args: list[str], book: AddressBook) -> str:
    name = args[0]
    record = book.find(name)
    if record is None:
        raise KeyError

    if not record.phones:
        return "No phones for this contact."

    return "; ".join(p.value for p in record.phones)


@input_error
def show_all(args: list[str], book: AddressBook) -> str:
    if args:
        raise ValueError

    if not book.data:
        return "No contacts saved."

    return "\n".join(str(record) for record in book.data.values())


@input_error
def add_birthday(args: list[str], book: AddressBook) -> str:
    name, bday, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError
    record.add_birthday(bday)
    return "Birthday added."


@input_error
def show_birthday(args: list[str], book: AddressBook) -> str:
    name = args[0]
    record = book.find(name)
    if record is None:
        raise KeyError
    if record.birthday is None:
        return "Birthday is not set."
    return str(record.birthday)


@input_error
def birthdays(args: list[str], book: AddressBook) -> str:
    if args:
        raise ValueError

    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No birthdays in the next week."

    lines = []
    for item in upcoming:
        lines.append(f"{item['name']}: {item['congratulation_date']}")
    return "\n".join(lines)


# -------------------------
# Main
# -------------------------
def main() -> None:
    book = AddressBook()
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ("close", "exit"):
            print("Good bye!")
            break

        if command == "hello":
            print("How can I help you?")
            continue

        if command == "add":
            print(add_contact(args, book))
            continue

        if command == "change":
            print(change_contact(args, book))
            continue

        if command == "phone":
            print(show_phone(args, book))
            continue

        if command == "all":
            print(show_all(args, book))
            continue

        if command == "add-birthday":
            print(add_birthday(args, book))
            continue

        if command == "show-birthday":
            print(show_birthday(args, book))
            continue

        if command == "birthdays":
            print(birthdays(args, book))
            continue

        if command == "":
            print("Invalid command.")
            continue

        print("Invalid command.")


if __name__ == "__main__":
    main()
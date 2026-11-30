
# LabDesk – Laboratory Equipment Lending Management System

## 1. Project Overview

LabDesk is a command-line application developed using Python and SQLite to manage laboratory equipment lending.

The system helps laboratory staff manage members, equipment, borrowing operations, and returns. It also checks lending rules, updates equipment availability, and generates alerts for overdue loans and low stock.

The project was developed collaboratively by a team of four students as part of COE203.

## 2. Project Objectives

- Manage laboratory members and their information.
- Manage laboratory equipment and available quantities.
- Record equipment borrowing and returning operations.
- Prevent borrowing when lending rules are not satisfied.
- Track loan due dates and overdue equipment.
- Display alerts for low stock and overdue loans.
- Store data persistently using an SQLite database.

## 3. Project Structure

The repository contains the following files and folders:

| File or Folder | Description |
|---|---|
| `labdesk.py` | Main application. Contains the database schema, LabDesk class, management operations, business rules, and command-line interface. |
| `test_labdesk.py` | Contains 12 automated tests using pytest to check the main application features and business rules. |
| `README.md` | Project documentation, installation instructions, commands, and system explanation. |
| `contributions/` | Contains four Markdown files documenting the contributions of the four team members. |
| `labdesk.db` | SQLite database file created when the application is initialized. It stores members, equipment, and loan records. |

## 4. Technologies Used

- **Python 3.10+** – Main programming language.
- **SQLite** – Database used to store application data.
- **Argparse** – Used to create and manage command-line commands.
- **Pytest** – Used to run automated tests.
- **Python Standard Library** – Used for database operations, dates, and application functionality.

## 5. Database Design

The application uses three main database tables:

### Members
Stores information about laboratory members.

- `id`: Unique member ID.
- `name`: Member's full name.
- `email`: Member's email address.
- `loan_limit`: Maximum number of active loans allowed.

### Items
Stores laboratory equipment information.

- `id`: Unique equipment ID.
- `tag`: Unique equipment identifier.
- `name`: Equipment name.
- `total`: Total number of units.
- `available`: Number of available units.

### Loans
Stores borrowing and returning records.

- `id`: Unique loan ID.
- `member_id`: ID of the member borrowing the equipment.
- `item_id`: ID of the borrowed equipment.
- `borrowed_on`: Borrowing date.
- `due_on`: Return due date.
- `returned_on`: Actual return date.

## 6. Main Features

### Member Management
- Add new members.
- List registered members.
- Update member information.
- Delete members when their loan history allows it.

### Equipment Management
- Add new laboratory equipment.
- Display equipment records.
- Update equipment information.
- Delete equipment when its loan history allows it.
- Track total and available quantities.

### Borrowing and Returning
- Borrow available equipment.
- Record borrowing and due dates.
- Return borrowed equipment.
- Automatically update available quantities.

### Alerts
- Identify overdue loans.
- Display low-stock equipment alerts.
- Display late-return alerts.

## 7. Business Rules

The application applies several rules to protect the accuracy of the lending system:

1. A member with overdue loans cannot borrow additional equipment.
2. A member has a default loan limit of three active loans.
3. Equipment cannot be borrowed when no units are available.
4. A low-stock alert is generated when available quantity is one or less.
5. A loan has a default borrowing period of seven days.
6. Equipment quantity cannot be reduced below the number of units currently on loan.
7. Members and equipment with loan history cannot be deleted.
8. A loan cannot be returned more than once.
9. Borrowing and returning operations update the related records using database transactions.

## 8. Installation and Requirements

Requirements:

- Python 3.10 or newer.
- Pytest for running the automated tests.

The application uses Python's standard library and does not require additional packages to run its main features.

To install pytest, run:

```bash
python -m pip install pytest
```

## 9. How to Run the Application

Open a terminal in the project directory.

### Step 1: Initialize the Database

```bash
python labdesk.py init
```

This creates and initializes the SQLite database.

### Step 2: Add a Member

```bash
python labdesk.py member add "Deniz Kaya" deniz@uni.edu
```

### Step 3: Add Equipment

```bash
python labdesk.py item add OSC-01 "Oscilloscope" 1
```

### Step 4: Borrow Equipment

```bash
python labdesk.py borrow 1 OSC-01
```

### Step 5: View Loans

```bash
python labdesk.py loans
```

### Step 6: Return Equipment

```bash
python labdesk.py return 1
```

### Step 7: View Alerts

```bash
python labdesk.py alerts
```

## 10. Running Automated Tests

The project includes 12 automated tests.

Run the tests using:

```bash
python -m pytest -q
```

The tests cover:

- Member management.
- Equipment management.
- Duplicate email prevention.
- Borrowing and returning operations.
- Equipment availability.
- Loan limits.
- Overdue borrowing restrictions.
- Late-return alerts.
- Prevention of double returns.
- Equipment quantity restrictions.
- Deletion restrictions.
- Data persistence between runs.

## 11. Team Contributions

This project was developed collaboratively by four team members.

Each team member's contribution details are documented in a separate Markdown file inside the `contributions/` directory.

## 12. Conclusion

LabDesk provides a simple and organized solution for laboratory equipment lending management. It combines Python programming with SQLite database management to handle members, equipment, loans, returns, and alerts.

The project demonstrates the practical use of object-oriented programming, database operations, command-line interfaces, business rules, and automated testing.

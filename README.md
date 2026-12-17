# Taxi_Boooking_System
Taxi Booking System made with Python, Tkinter as GUI and MySQL database
# CityRide – Taxi Booking System

## 1. Project Overview

CityRide is a Python-based Taxi Booking System developed to make the process of booking and managing taxi rides easier and more organised. The system provides a graphical user interface where customers can book rides, drivers can view their assigned trips, and administrators can manage the overall system.

The application uses Python Tkinter for the graphical user interface and MySQL for storing and managing data.

## 2. Features

### Customer
- Register and log in to a customer account.
- Book a taxi by entering pickup and drop-off locations.
- View estimated fare and journey time.
- View personal booking history.
- Update or cancel bookings.

### Driver
- Log in using a driver account.
- View assigned trips.
- Check trip details and booking information.

### Admin
- Create the initial administrator account.
- Manage and view customer bookings.
- Register customer and driver accounts.
- View booking information.
- Manage driver assignments.

### Additional Features
- Automatic driver assignment.
- Booking status management.
- Estimated journey time with an additional traffic buffer.
- Input validation and error messages.
- MySQL database integration.

## 3. Technologies Used

Technologies and their purpose

 Python- Main programming language 
 Tkinter - Graphical User Interface (GUI) 
 MySQL - Database management 
 MySQL Workbench - Database creation and management 
 VS Code - Code development environment 

## 4. System Requirements

- Python 3.x
- MySQL Server
- MySQL Workbench (optional, for database management)
- Visual Studio Code or another Python IDE
- Required Python libraries

## 5. Installation and Setup

Follow these steps to run the project:

1. Clone or download the project repository.
2. Open the project folder in Visual Studio Code.
3. Install the required Python packages.
4. Make sure MySQL Server is running.
5. Create and configure the CityRide database.
6. Update the database connection details in `db_connection.py`.
7. Run the main Python file.

### Install Required Packages

```bash
pip install mysql-connector-python
```

### Run the Application

```bash
python main.py
```

## 6. Project Structure

The project is organised into different Python files to make the code easier to understand and maintain.

- `main.py` – Main application file that starts the system and manages the GUI.
- `db_connection.py` – Handles the connection between Python and the MySQL database.
- `user_account.py` – Handles user registration, login and account-related operations.
- `booking_manager.py` – Handles booking creation, updates, cancellations and driver assignments.

## 7. User Roles

CityRide supports three types of users:

- **Customer:** Can register, log in and book taxi rides.
- **Driver:** Can log in and view assigned trips.
- **Admin:** Can manage accounts, bookings and driver assignments.

## 8. Purpose of the Project

The main purpose of CityRide is to provide a simple and user-friendly taxi booking application. It demonstrates the practical use of Python programming, GUI development, database connectivity and software development concepts.

## 9. Author

Developed as an individual academic project as part of the BSc (Hons) Software Engineering programme.

**Project Name:** CityRide – Taxi Booking System

**Programming Language:** Python

import mysql.connector
from mysql.connector import Error
import os

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": os.getenv("CITYRIDE_DB_PASSWORD", "Dipika"),
    "database": "cityride_db"
}


def get_server_connection():
    """Connect to MySQL server before selecting the CityRide database."""
    config = DB_CONFIG.copy()
    config.pop("database")
    return mysql.connector.connect(**config)


def get_connection():
    """Connect directly to the existing CityRide database."""
    if not DB_CONFIG["password"]:
        raise RuntimeError(
            "MySQL password is not set. In PowerShell run:\n"
            '$env:CITYRIDE_DB_PASSWORD="your_mysql_password"'
        )
    return mysql.connector.connect(**DB_CONFIG)


def initialize_database():
    """
    Create the database/tables if missing.
    Add distance_km to older bookings tables without deleting records.
    """
    connection = None
    cursor = None

    try:
        if not DB_CONFIG["password"]:
            return False, (
                "MySQL password is not set. In PowerShell run:\n"
                '$env:CITYRIDE_DB_PASSWORD="your_mysql_password"'
            )

        connection = get_server_connection()
        cursor = connection.cursor()

        cursor.execute("CREATE DATABASE IF NOT EXISTS cityride_db")
        cursor.execute("USE cityride_db")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(100) NOT NULL,
                username VARCHAR(50) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                phone VARCHAR(25),
                email VARCHAR(120),
                role ENUM('customer', 'driver', 'admin') NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                booking_id INT AUTO_INCREMENT PRIMARY KEY,
                customer_id INT NOT NULL,
                driver_id INT NULL,
                pickup VARCHAR(150) NOT NULL,
                dropoff VARCHAR(150) NOT NULL,
                journey_start DATETIME NOT NULL,
                estimated_minutes INT NOT NULL,
                traffic_buffer INT NOT NULL DEFAULT 30,
                status ENUM('Pending', 'Confirmed', 'Cancelled', 'Completed')
                    NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_booking_customer FOREIGN KEY (customer_id)
                    REFERENCES users(user_id),
                CONSTRAINT fk_booking_driver FOREIGN KEY (driver_id)
                    REFERENCES users(user_id)
            )
        """)

        # Check the existing table before adding the new column.
        # This is a safe migration: it does not drop existing records.
        cursor.execute("SHOW COLUMNS FROM bookings LIKE 'distance_km'")
        if cursor.fetchone() is None:
            cursor.execute(
                "ALTER TABLE bookings ADD COLUMN distance_km DECIMAL(10,2) NULL"
            )

        # Add the fare column to existing databases without deleting bookings.
        cursor.execute("SHOW COLUMNS FROM bookings LIKE 'fare'")
        if cursor.fetchone() is None:
            cursor.execute(
                "ALTER TABLE bookings ADD COLUMN fare DECIMAL(10,2) NULL"
            )

        # Fill the fare for older bookings that already have a distance.
        cursor.execute("""
            UPDATE bookings
            SET fare = ROUND(distance_km * 60, 2)
            WHERE fare IS NULL AND distance_km IS NOT NULL
        """)

        connection.commit()
        return True, "CityRide database and tables are ready."

    except Error as error:
        return False, str(error)

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

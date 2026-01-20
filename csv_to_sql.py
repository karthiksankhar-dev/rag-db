# csv_to_mysql_updated.py
import os
import math
import pandas as pd
import mysql.connector
from mysql.connector import Error

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "asdf1234")
MYSQL_DB = os.getenv("MYSQL_DB", "supermarket_db")
CSV_PATH = os.getenv("CSV_PATH", "enhanced_supermarket_dataset.csv")
TABLE_NAME = os.getenv("TABLE_NAME", "supermarket_data")

# Schema for supermarket_data; align to your CSV headers used below.
CREATE_DB_SQL = f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DB}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
CREATE_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS `{TABLE_NAME}` (
  `invoice_id` VARCHAR(64) PRIMARY KEY,
  `branch` VARCHAR(16),
  `city` VARCHAR(128),
  `customer_type` VARCHAR(64),
  `gender` VARCHAR(32),
  `product_line` VARCHAR(128),
  `unit_price` DECIMAL(10,2),
  `quantity` INT,
  `tax_5_percent` DECIMAL(10,2),
  `total` DECIMAL(12,2),
  `date` DATE,
  `time` TIME,
  `payment` VARCHAR(64),
  `cogs` DECIMAL(12,2),
  `gross_margin_percentage` DECIMAL(6,4),
  `gross_income` DECIMAL(12,2),
  `rating` DECIMAL(4,2),
  `customer_names` VARCHAR(128),
  `phone_numbers` VARCHAR(64)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

INSERT_SQL = f"""
INSERT INTO `{TABLE_NAME}` (
  invoice_id, branch, city, customer_type, gender,
  product_line, unit_price, quantity, tax_5_percent, total,
  date, time, payment, cogs, gross_margin_percentage,
  gross_income, rating, customer_names, phone_numbers
) VALUES (
  %s, %s, %s, %s, %s,
  %s, %s, %s, %s, %s,
  %s, %s, %s, %s, %s,
  %s, %s, %s, %s
) ON DUPLICATE KEY UPDATE
  branch=VALUES(branch),
  city=VALUES(city),
  customer_type=VALUES(customer_type),
  gender=VALUES(gender),
  product_line=VALUES(product_line),
  unit_price=VALUES(unit_price),
  quantity=VALUES(quantity),
  tax_5_percent=VALUES(tax_5_percent),
  total=VALUES(total),
  date=VALUES(date),
  time=VALUES(time),
  payment=VALUES(payment),
  cogs=VALUES(cogs),
  gross_margin_percentage=VALUES(gross_margin_percentage),
  gross_income=VALUES(gross_income),
  rating=VALUES(rating),
  customer_names=VALUES(customer_names),
  phone_numbers=VALUES(phone_numbers);
"""

def _to_float(x):
    if x is None:
        return None
    if isinstance(x, str) and x.strip() == "":
        return None
    try:
        v = float(x)
        if math.isnan(v):
            return None
        return v
    except Exception:
        return None

def _to_int(x):
    fx = _to_float(x)
    return int(fx) if fx is not None else None

def _to_date(x):
    if pd.isna(x):
        return None
    try:
        return pd.to_datetime(x).date()
    except Exception:
        return None

def _to_time(x, fmt=None):
    if pd.isna(x):
        return None
    try:
        if fmt:
            return pd.to_datetime(x, format=fmt).time()
        # Try auto
        return pd.to_datetime(x).time()
    except Exception:
        return None

def ensure_database_and_table():
    admin = None
    try:
        admin = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            autocommit=True,
        )
        cur = admin.cursor()
        cur.execute(CREATE_DB_SQL)
        cur.close()
        admin.close()

        # Connect to the DB and ensure table
        conn = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DB,
            autocommit=True,
        )
        cur = conn.cursor()
        cur.execute(CREATE_TABLE_SQL)
        cur.close()
        conn.close()
        print(f"✅ Ensured database `{MYSQL_DB}` and table `{TABLE_NAME}`")
    except Error as e:
        raise RuntimeError(f"MySQL ensure DB/table failed: {e}")
    finally:
        if admin and admin.is_connected():
            admin.close()

def upload_csv_to_mysql():
    connection = None
    cursor = None
    try:
        ensure_database_and_table()

        if not os.path.exists(CSV_PATH):
            raise FileNotFoundError(f"CSV not found at {CSV_PATH}")

        df = pd.read_csv(CSV_PATH)
        print(f"Loading {len(df)} records from {CSV_PATH} into MySQL...")

        connection = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DB,
            autocommit=False,
        )
        cursor = connection.cursor()

        rows = 0
        for idx, row in df.iterrows():
            # Column names mapped from your CSV
            invoice_id = str(row.get("Invoice ID", "")).strip() or None
            invoice_id = str(row.get("Invoice ID", "")).strip() or None
            branch = str(row.get("Branch", "")).strip() or None
            city = str(row.get("City", "")).strip() or None
            customer_type = str(row.get("Customer type", "")).strip() or None
            gender = str(row.get("Gender", "")).strip() or None
            product_line = str(row.get("Product line", "")).strip() or None
            unit_price = _to_float(row.get("Unit price"))
            quantity = _to_int(row.get("Quantity"))
            tax_5_percent = _to_float(row.get("Tax 5%"))
            total = _to_float(row.get("Total"))
            date_val = _to_date(row.get("Date"))
            # Your example used format '%H:%M'; keep auto first, fallback to '%H:%M'
            time_val = _to_time(row.get("Time")) or _to_time(row.get("Time"), fmt="%H:%M")
            payment = str(row.get("Payment", "")).strip() or None
            cogs = _to_float(row.get("cogs") if "cogs" in row else row.get("COGS"))
            gross_margin_percentage = _to_float(row.get("gross margin percentage"))
            gross_income = _to_float(row.get("gross income"))
            rating = _to_float(row.get("Rating"))
            customer_names = str(row.get("Customer_names", "")).strip() or None
            phone_numbers = str(row.get("Phone_numbers", "")).strip() or None
            

            if not invoice_id:
                # Skip rows without a primary key
                continue

            cursor.execute(
                INSERT_SQL,
                (
                    invoice_id, branch, city, customer_type, gender,
                    product_line, unit_price, quantity, tax_5_percent, total,
                    date_val, time_val, payment, cogs, gross_margin_percentage,
                    gross_income, rating, customer_names, phone_numbers
                )
            )
            rows += 1

            if rows % 500 == 0:
                connection.commit()
                print(f"… committed {rows} rows")

        connection.commit()
        print(f"✅ Successfully uploaded {rows} records to `{MYSQL_DB}.{TABLE_NAME}`")

    except Error as e:
        if connection:
            connection.rollback()
        print(f"❌ MySQL Error: {e}")
    except Exception as e:
        if connection:
            connection.rollback()
        print(f"❌ General Error: {e}")
    finally:
        try:
            if cursor:
                cursor.close()
        except Exception:
            pass
        try:
            if connection and connection.is_connected():
                connection.close()
        except Exception:
            pass
        print("🔒 Connection closed.")

if __name__ == "__main__":
    upload_csv_to_mysql()

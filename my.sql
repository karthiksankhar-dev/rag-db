-- Create database
CREATE DATABASE supermarket_db;
USE supermarket_db;

-- Create main table
CREATE TABLE supermarket_data (
    id INT AUTO_INCREMENT,
    invoice_id VARCHAR(50) NOT NULL,
    branch VARCHAR(50) NOT NULL,
    city VARCHAR(100) NOT NULL,
    customer_type VARCHAR(50) NOT NULL,
    gender VARCHAR(10) NOT NULL,
    product_line VARCHAR(255) NOT NULL,
    unit_price DECIMAL(10 , 2 ) NOT NULL,
    quantity INT NOT NULL,
    tax_5_percent DECIMAL(10 , 2 ) NOT NULL,
    total DECIMAL(12 , 2 ) NOT NULL,
    date DATE NOT NULL,
    time TIME NOT NULL,
    payment VARCHAR(50) NOT NULL,
    cogs DECIMAL(10 , 2 ) NOT NULL,
    gross_margin_percentage DECIMAL(5 , 2 ) NOT NULL,
    gross_income DECIMAL(10 , 2 ) NOT NULL,
    rating DECIMAL(3 , 1 ) NOT NULL,
    customer_names VARCHAR(255) NOT NULL,
    phone_numbers VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY unique_invoice (invoice_id),
    INDEX idx_customer_name (customer_names),
    INDEX idx_branch (branch),
    INDEX idx_city (city),
    INDEX idx_date (date),
    INDEX idx_customer_type (customer_type),
    INDEX idx_product_line (product_line)
);
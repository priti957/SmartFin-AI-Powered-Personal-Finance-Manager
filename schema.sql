
-- ==========================================
-- AI-Based Smart Personal Finance System
-- Database Schema
-- ==========================================

-- 1. Create Database
CREATE DATABASE IF NOT EXISTS smart_finance;

USE smart_finance;


-- ==========================================
-- 2. USERS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS users (

    id INT AUTO_INCREMENT PRIMARY KEY,

    name VARCHAR(100) NOT NULL,

    email VARCHAR(150) NOT NULL UNIQUE,

    password_hash VARCHAR(255) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

);


-- ==========================================
-- 3. TRANSACTIONS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS transactions (

    id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    txn_type ENUM('income', 'expense') NOT NULL,

    amount DECIMAL(12,2) NOT NULL,

    category VARCHAR(100) NOT NULL,

    description VARCHAR(255),

    txn_date DATE NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_transaction_user
        FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    INDEX idx_user_date (user_id, txn_date)

);


-- ==========================================
-- 4. BUDGETS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS budgets (

    id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    month CHAR(7) NOT NULL,

    category VARCHAR(100) NOT NULL,

    limit_amount DECIMAL(12,2) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_budget_user
        FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    UNIQUE KEY unique_user_month_category
        (user_id, month, category)

);


-- ==========================================
-- 5. CHECK DATABASE TABLES
-- ==========================================

SHOW TABLES;

DESCRIBE users;

DESCRIBE transactions;

DESCRIBE budgets;

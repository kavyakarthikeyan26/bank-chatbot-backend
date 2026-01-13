import sqlite3
from werkzeug.security import generate_password_hash

# ---------- Database ----------
DB_FILE = "bank.db"
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()

# ---------- Drop existing tables ----------
cur.executescript("""
DROP TABLE IF EXISTS customer;
DROP TABLE IF EXISTS account;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS faq;
DROP TABLE IF EXISTS chat_history;
""")

# ---------- Create tables ----------
cur.executescript("""
CREATE TABLE IF NOT EXISTS customer (
    customer_id INTEGER PRIMARY KEY,
    name TEXT,
    email TEXT,
    phone TEXT,
    password TEXT
);

CREATE TABLE IF NOT EXISTS account (
    account_id INTEGER PRIMARY KEY,
    customer_id INTEGER,
    account_type TEXT,
    balance REAL,
    branch TEXT,
    status TEXT,
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id)
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER,
    date_time TEXT,
    amount REAL,
    type TEXT,
    description TEXT,
    FOREIGN KEY (account_id) REFERENCES account(account_id)
);

CREATE TABLE IF NOT EXISTS faq (
    faq_id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT,
    answer TEXT,
    category TEXT
);

CREATE TABLE IF NOT EXISTS chat_history (
    chat_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    message TEXT,
    sender TEXT,
    timestamp TEXT,
    session_id TEXT,
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id)
);
""")

# ---------- Insert customers with passwords ----------
customers = [
    (1, 'Krithi', 'krithi@gmail.com', '9876543210', generate_password_hash('Krithi@123')),
    (2, 'Rahul', 'rahul123@gmail.com', '9876543211', generate_password_hash('Rahul@123')),
    (3, 'Priya', 'priya@gmail.com', '9876543212', generate_password_hash('Priya_1')),
    (4, 'Kumar', 'kumar@gmail.com', '9876543213', generate_password_hash('Kumar@321')),
    (5, 'Sneha Reddy', 'snehareddy@gmail.com', '9876543214', generate_password_hash('Sneha#1'))
]
cur.executemany("INSERT INTO customer VALUES (?, ?, ?, ?, ?)", customers)

# ---------- Insert accounts ----------
accounts = [
    (1001, 1, 'Savings', 45250.75, 'Chennai Main', 'Active'),
    (1002, 2, 'Current', 125000.50, 'Mumbai Central', 'Active'),
    (1003, 3, 'Savings', 78900.25, 'Delhi North', 'Active'),
    (1004, 4, 'Salary', 52000.00, 'Bangalore East', 'Active'),
    (1005, 5, 'Savings', 95500.80, 'Hyderabad West', 'Active'),
    (1006, 1, 'Fixed Deposit', 200000.00, 'Chennai Main', 'Active'),
]
cur.executemany("INSERT INTO account VALUES (?, ?, ?, ?, ?, ?)", accounts)

# ---------- Insert transactions ----------
transactions = [
    # 1001 - Krithi
    (1001, '2026-01-08 10:30', 2000.00, 'debit', 'ATM Withdrawal'),
    (1001, '2026-01-07 14:15', 5000.00, 'credit', 'Salary Credit'),
    (1001, '2026-01-06 09:00', 1200.00, 'debit', 'Grocery Shopping'),
    (1001, '2026-01-05 18:40', 800.00, 'debit', 'Fuel Payment'),
    (1001, '2026-01-04 11:20', 1500.00, 'debit', 'Online Shopping'),

    # 1002 - Rahul
    (1002, '2026-01-08 15:45', 25000.00, 'credit', 'Business Payment Received'),
    (1002, '2026-01-07 10:20', 15000.00, 'debit', 'Vendor Payment'),
    (1002, '2026-01-06 16:30', 8000.00, 'debit', 'Office Rent'),
    (1002, '2026-01-05 12:10', 5000.00, 'debit', 'Electricity Bill'),
    (1002, '2026-01-04 09:00', 30000.00, 'credit', 'Client Payment'),

    # 1003 - Priya
    (1003, '2026-01-08 08:15', 3000.00, 'credit', 'Freelance Payment'),
    (1003, '2026-01-07 19:30', 2500.00, 'debit', 'Restaurant & Shopping'),
    (1003, '2026-01-06 11:45', 1000.00, 'debit', 'Medical Bills'),
    (1003, '2026-01-05 14:20', 500.00, 'debit', 'Movie Tickets'),
    (1003, '2026-01-04 10:00', 4000.00, 'credit', 'Project Payment'),

    # 1004 - Kumar
    (1004, '2026-01-07 00:05', 52000.00, 'credit', 'Monthly Salary'),
    (1004, '2026-01-06 20:15', 15000.00, 'debit', 'Rent Payment'),
    (1004, '2026-01-05 18:30', 3000.00, 'debit', 'Utilities'),
    (1004, '2026-01-04 12:45', 2000.00, 'debit', 'Gym Membership'),
    (1004, '2026-01-03 16:20', 5000.00, 'debit', 'EMI Payment'),

    # 1005 - Sneha
    (1005, '2026-01-08 13:20', 10000.00, 'credit', 'Bonus Received'),
    (1005, '2026-01-07 17:45', 4000.00, 'debit', 'Shopping'),
    (1005, '2026-01-06 10:30', 2500.00, 'debit', 'Insurance Premium'),
    (1005, '2026-01-05 15:10', 1800.00, 'debit', 'Mobile Recharge & Bills'),
    (1005, '2026-01-04 09:20', 6000.00, 'credit', 'Dividend Credit'),
]
cur.executemany(
    "INSERT INTO transactions (account_id, date_time, amount, type, description) VALUES (?, ?, ?, ?, ?)",
    transactions
)

# ---------- Insert FAQs ----------
faqs = [
    ('How to reset my PIN?', 'You can reset your ATM PIN by visiting any branch with valid ID, calling 1-800-BANK-HELP, or using "Forgot PIN" in app.', 'Account Management'),
    ('How to change my registered mobile number?', 'Visit your branch with ID proof and submit a mobile number change form.', 'Account Management'),
    ('How to update my email address?', 'Update via internet banking, mobile app, or branch.', 'Account Management'),
    ('How to close my account?', 'Visit branch with ID proof, passbook, and clear pending transactions.', 'Account Management'),
]
cur.executemany("INSERT INTO faq (question, answer, category) VALUES (?, ?, ?)", faqs)

# ---------- Commit and Close ----------
conn.commit()
conn.close()

print(" Database created successfully with:")
print(f"   - {len(customers)} customers (with passwords)")
print(f"   - {len(accounts)} accounts")
print(f"   - {len(transactions)} transactions")
print(f"   - {len(faqs)} FAQs")

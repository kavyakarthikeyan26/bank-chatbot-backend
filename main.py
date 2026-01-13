import sqlite3
from datetime import datetime
import uuid
from werkzeug.security import check_password_hash

# ---------- Database ----------
DB_FILE = "bank.db"

def get_connection():
    return sqlite3.connect(DB_FILE)

# ---------- Utilities ----------
def mask_account(acc_id):
    return f"XXXX{str(acc_id)[-4:]}"

def save_chat_message(customer_id, message, sender, session_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cur.execute("""
            INSERT INTO chat_history (customer_id, message, sender, timestamp, session_id)
            VALUES (?, ?, ?, ?, ?)
        """, (customer_id, message, sender, timestamp, session_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error saving chat: {e}")

def get_chat_history(customer_id, session_id=None, limit=20):
    conn = get_connection()
    cur = conn.cursor()
    if session_id:
        cur.execute("""
            SELECT message, sender, timestamp
            FROM chat_history
            WHERE customer_id = ? AND session_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (customer_id, session_id, limit))
    else:
        cur.execute("""
            SELECT message, sender, timestamp, session_id
            FROM chat_history
            WHERE customer_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (customer_id, limit))
    history = cur.fetchall()
    conn.close()
    return history

def fetch_customer_by_id(customer_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT customer_id, name, email FROM customer WHERE customer_id = ?",
        (customer_id,)
    )
    customer = cur.fetchone()
    conn.close()
    return customer

def fetch_customer_accounts(customer_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT account_id, account_type, balance, branch, status
        FROM account
        WHERE customer_id = ?
    """, (customer_id,))
    accounts = cur.fetchall()
    conn.close()
    return accounts

def fetch_transactions(account_id, limit=5):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT date_time, type, amount, description
        FROM transactions
        WHERE account_id = ?
        ORDER BY date_time DESC
        LIMIT ?
    """, (account_id, limit))
    rows = cur.fetchall()
    conn.close()
    return rows

def fetch_all_faqs(category=None):
    conn = get_connection()
    cur = conn.cursor()
    if category:
        cur.execute(
            "SELECT question, answer FROM faq WHERE category = ?",
            (category,)
        )
    else:
        cur.execute("SELECT question, answer FROM faq")
    faqs = cur.fetchall()
    conn.close()
    return faqs

def list_all_customers():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT customer_id, name, email FROM customer")
    customers = cur.fetchall()
    conn.close()
    return customers

# ---------- Chatbot ----------
def run_chatbot():
    print("=" * 60)
    print("Welcome to BankBot")
    print("=" * 60)
    print("Your intelligent banking assistant")
    print("Type 'exit' to quit | Type 'switch' to change user")
    print("Type 'history' to view past conversations\n")

    print("Available customers:")
    for c in list_all_customers():
        print(f"Customer ID: {c[0]} - {c[1]} ({c[2]})")

    customer_id = None
    customer_name = None
    session_id = str(uuid.uuid4())

    # ------------------- LOGIN WITH PASSWORD -------------------
    while not customer_id:
        try:
            cid = int(input("\nEnter your Customer ID to login: ").strip())
            customer = fetch_customer_by_id(cid)
            if customer:
                cust_id, customer_name, email = customer

                # Fetch hashed password from DB
                conn = get_connection()
                cur = conn.cursor()
                cur.execute("SELECT password FROM customer WHERE customer_id = ?", (cust_id,))
                hashed_password = cur.fetchone()[0]
                conn.close()

                # Ask for password
                pwd = input("Enter your password: ").strip()
                if check_password_hash(hashed_password, pwd):
                    customer_id = cust_id
                    session_id = str(uuid.uuid4())
                    print(f"\n✅ Welcome, {customer_name}")
                    print(f"Email: {email}")
                    print(f"Session ID: {session_id[:8]}\n")
                    save_chat_message(customer_id, "User logged in", "system", session_id)
                else:
                    print("❌ Incorrect password. Try again.")
            else:
                print("Invalid Customer ID.")
        except ValueError:
            print("Please enter a valid number.")

    accounts = fetch_customer_accounts(customer_id)
    if not accounts:
        print("No accounts found.")
        return

    # ------------------- CHAT LOOP -------------------
    while True:
        user_input = input(f"{customer_name}: ").strip()

        if user_input.lower() == "exit":
            save_chat_message(customer_id, "User logged out", "system", session_id)
            print("Thank you for using BankBot.")
            break

        if user_input.lower() == "switch":
            save_chat_message(customer_id, "User switched account", "system", session_id)
            print("Switching user...\n")
            run_chatbot()
            return

        if user_input.lower() == "history":
            print("\nRecent Chat History")
            print("-" * 60)
            history = get_chat_history(customer_id, limit=10)
            for msg, sender, timestamp in reversed(history):
                if sender != "system":
                    prefix = "You" if sender == "user" else "Bot"
                    print(f"[{timestamp}] {prefix}: {msg[:100]}")
            print("-" * 60)
            continue

        if not user_input:
            continue

        save_chat_message(customer_id, user_input, "user", session_id)
        user_input_lower = user_input.lower()
        response = ""

        if "balance" in user_input_lower:
            response = "Account Balances\n\n"
            for acc_id, acc_type, balance, branch, status in accounts:
                response += f"{acc_type} ({mask_account(acc_id)})\n"
                response += f"Balance: ₹{balance:,.2f}\n"
                response += f"Branch: {branch}\n"
                response += f"Status: {status}\n\n"

        elif any(word in user_input_lower for word in ["transaction", "transactions"]):
            acc_id, acc_type, *_ = accounts[0]
            transactions = fetch_transactions(acc_id)
            response = f"Last {len(transactions)} transactions for {acc_type} account\n\n"
            for date_time, t_type, amount, desc in transactions:
                response += f"{date_time}\n{t_type.upper()}: ₹{amount:,.2f} - {desc}\n\n"

        elif "account" in user_input_lower:
            response = f"Account Information for {customer_name}\n\n"
            for acc_id, acc_type, balance, branch, status in accounts:
                response += f"{acc_type}\n"
                response += f"Account Number: {mask_account(acc_id)}\n"
                response += f"Balance: ₹{balance:,.2f}\n"
                response += f"Branch: {branch}\n"
                response += f"Status: {status}\n\n"

        elif any(word in user_input_lower for word in ["faq", "help"]):
            faqs = fetch_all_faqs()
            response = "Frequently Asked Questions\n\n"
            for i, (q, a) in enumerate(faqs[:5], 1):
                response += f"{i}. {q}\nAnswer: {a}\n\n"

        else:
            response = (
                "To ensure I provide the correct information, could you please rephrase your request?\n\n"
                "You can ask about:\n"
                "Account balance\n"
                "Transaction history\n"
                "Account details\n"
                "FAQs\n"
                "Chat history\n"
                "Switch user\n"
                "Exit"
            )

        save_chat_message(customer_id, response, "bot", session_id)
        print(f"\nBot:\n{response}")
        print("-" * 60)

# ---------- Entry Point ----------
if __name__ == "__main__":
    run_chatbot()

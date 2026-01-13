from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
from datetime import datetime
import uuid
from werkzeug.security import check_password_hash

app = Flask(__name__)
CORS(app)

DB_FILE = "bank.db"

# ========================================
# DATABASE FUNCTIONS
# ========================================

def get_connection():
    return sqlite3.connect(DB_FILE)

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
        return True
    except Exception as e:
        print(f"Error saving chat: {e}")
        return False

def get_chat_history(customer_id, session_id=None, limit=20):
    conn = get_connection()
    cur = conn.cursor()
    if session_id:
        cur.execute("""
            SELECT message, sender, timestamp
            FROM chat_history
            WHERE customer_id = ? AND session_id = ?
            ORDER BY timestamp ASC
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
        "SELECT customer_id, name, email, password FROM customer WHERE customer_id = ?",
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

def clear_old_sessions(customer_id, current_session_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            DELETE FROM chat_history
            WHERE customer_id = ? AND session_id != ?
        """, (customer_id, current_session_id))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error clearing old sessions: {e}")
        return False

# ========================================
# API ENDPOINTS
# ========================================

@app.route('/', methods=['GET'])
def home():
    """Welcome page"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Banking Chatbot API</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 50px auto;
                padding: 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }
            .container {
                background: rgba(255,255,255,0.1);
                padding: 30px;
                border-radius: 10px;
                backdrop-filter: blur(10px);
            }
            h1 { margin-top: 0; }
            .endpoint {
                background: rgba(255,255,255,0.2);
                padding: 15px;
                margin: 10px 0;
                border-radius: 5px;
                font-family: monospace;
            }
            .method {
                display: inline-block;
                padding: 5px 10px;
                border-radius: 3px;
                font-weight: bold;
                margin-right: 10px;
            }
            .get { background: #4CAF50; }
            .post { background: #2196F3; }
            a { color: #FFD700; text-decoration: none; }
            a:hover { text-decoration: underline; }
            .status {
                display: inline-block;
                width: 10px;
                height: 10px;
                background: #4CAF50;
                border-radius: 50%;
                animation: pulse 2s infinite;
            }
            @keyframes pulse {
                0%, 100% { opacity: 1; }
                50% { opacity: 0.5; }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🏦 Banking Chatbot API</h1>
            <p><span class="status"></span> <strong>Status:</strong> Running</p>
            <p><strong>Version:</strong> 1.0</p>
            <p><strong>Base URL:</strong> http://localhost:5000</p>
            
            <h2>📚 Available Endpoints:</h2>
            
            <div class="endpoint">
                <span class="method get">GET</span>
                <a href="/health">/health</a>
                <br><small>Check API status</small>
            </div>
            
            <div class="endpoint">
                <span class="method get">GET</span>
                <a href="/customers">/customers</a>
                <br><small>List all customers</small>
            </div>
            
            <div class="endpoint">
                <span class="method post">POST</span>
                /login
                <br><small>Body: {"customer_id": 1, "password": "password123"}</small>
            </div>
            
            <div class="endpoint">
                <span class="method post">POST</span>
                /chat
                <br><small>Body: {"customer_id": 1, "session_id": "xyz", "query": "show balance"}</small>
            </div>
            
            <div class="endpoint">
                <span class="method post">POST</span>
                /chat/history
                <br><small>Body: {"customer_id": 1, "session_id": "xyz"}</small>
            </div>
            
            <h2>🧪 Quick Test:</h2>
            <p>1. Click <a href="/health">Health Check</a></p>
            <p>2. Click <a href="/customers">View Customers</a></p>
            <p>3. Use React frontend or Postman for POST requests</p>
            
            <p style="margin-top: 30px; text-align: center; opacity: 0.8;">
                <small>Built with Flask & SQLite | Smart FAQ Answering</small>
            </p>
        </div>
    </body>
    </html>
    """

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "ok",
        "message": "Banking Chatbot API is running",
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })

@app.route('/customers', methods=['GET'])
def get_customers():
    try:
        customers = list_all_customers()
        customer_list = []
        for c in customers:
            customer_list.append({
                "customer_id": c[0],
                "name": c[1],
                "email": c[2]
            })
        return jsonify({
            "success": True,
            "customers": customer_list
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.json
        customer_id = data.get('customer_id')
        password = data.get('password')

        if not customer_id:
            return jsonify({
                "success": False,
                "error": "customer_id is required"
            }), 400

        customer = fetch_customer_by_id(customer_id)

        if customer:
            # Check password if provided, otherwise allow login without password (for demo)
            if password and len(customer) > 3 and customer[3]:
                if not check_password_hash(customer[3], password):
                    return jsonify({
                        "success": False,
                        "error": "Invalid password"
                    }), 401
            
            session_id = str(uuid.uuid4())
            clear_old_sessions(customer[0], session_id)
            save_chat_message(customer[0], "User logged in", "system", session_id)
            
            return jsonify({
                "success": True,
                "customer": {
                    "customer_id": customer[0],
                    "name": customer[1],
                    "email": customer[2]
                },
                "session_id": session_id,
                "message": f"Welcome, {customer[1]}!"
            })
        else:
            return jsonify({
                "success": False,
                "error": "Customer not found"
            }), 404

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        query = data.get('query', '').strip()
        customer_id = data.get('customer_id')
        session_id = data.get('session_id')

        if not customer_id or not session_id:
            return jsonify({
                "success": False,
                "error": "customer_id and session_id are required"
            }), 401
        
        if not query:
            return jsonify({
                "success": False,
                "error": "Please provide a query"
            }), 400

        customer = fetch_customer_by_id(customer_id)
        if not customer:
            return jsonify({
                "success": False,
                "error": "Invalid customer ID"
            }), 401

        customer_id, customer_name, email = customer[0], customer[1], customer[2]
        accounts = fetch_customer_accounts(customer_id)

        if not accounts:
            response = f"Hello {customer_name}, no accounts found for your profile."
            save_chat_message(customer_id, query, "user", session_id)
            save_chat_message(customer_id, response, "bot", session_id)
            return jsonify({
                "success": True,
                "response": response,
                "session_id": session_id
            })

        save_chat_message(customer_id, query, "user", session_id)

        user_input_lower = query.lower()
        response = ""

        # ========================================
        # BALANCE QUERY
        # ========================================
        if "balance" in user_input_lower:
            response = "💰 Account Balances\n\n"
            for acc_id, acc_type, balance, branch, status in accounts:
                response += f"• {acc_type} ({mask_account(acc_id)})\n"
                response += f"  Balance: ₹{balance:,.2f}\n"
                response += f"  Branch: {branch}\n"
                response += f"  Status: {status}\n\n"
        
        # ========================================
        # TRANSACTION QUERY
        # ========================================
        elif any(word in user_input_lower for word in ["transaction", "transactions", "history"]):
            acc_id, acc_type = accounts[0][0], accounts[0][1]
            transactions = fetch_transactions(acc_id)
            response = f"📊 Last {len(transactions)} transactions ({acc_type}):\n\n"
            for date_time, t_type, amount, desc in transactions:
                emoji = "✅" if t_type == "credit" else "❌"
                response += f"{emoji} {date_time}\n"
                response += f"   {t_type.upper()}: ₹{amount:,.2f}\n"
                response += f"   {desc}\n\n"
        
        # ========================================
        # ACCOUNT INFO QUERY
        # ========================================
        elif "account" in user_input_lower and ("info" in user_input_lower or "detail" in user_input_lower):
            response = f"📋 Account Information for {customer_name}\n\n"
            for acc_id, acc_type, balance, branch, status in accounts:
                response += f"▫️ {acc_type}\n"
                response += f"   Account Number: {mask_account(acc_id)}\n"
                response += f"   Balance: ₹{balance:,.2f}\n"
                response += f"   Branch: {branch}\n"
                response += f"   Status: {status}\n\n"
        
        # ========================================
        # FAQ HANDLING - SMART DIRECT ANSWERS
        # ========================================
        elif any(word in user_input_lower for word in ["how", "what", "when", "where", "reset", "pin", "customer care", "card", "loan", "interest", "timings", "help", "?", "close", "open", "apply", "transfer", "neft", "imps"]):
            
            all_faqs = fetch_all_faqs()
            best_match = None
            best_match_score = 0
            
            for question, answer in all_faqs:
                question_lower = question.lower()
                score = 0
                
                # Keyword matching with weights
                keywords = {
                    "pin": 5, "reset": 3, "customer care": 5, "timing": 5, "timings": 5,
                    "card": 3, "debit card": 5, "credit card": 5, "lost": 4, "lose": 4,
                    "loan": 3, "personal loan": 5, "home loan": 5, "interest": 3,
                    "minimum balance": 5, "balance": 2, "mobile": 3, "email": 3,
                    "close account": 5, "open account": 5, "atm": 3, "withdraw": 3,
                    "transfer": 3, "neft": 5, "imps": 5, "rtgs": 5, "cheque": 3,
                    "statement": 3, "activate": 4, "block": 4, "complaint": 4,
                    "apply": 3, "fixed deposit": 5, "fd": 4, "savings": 2
                }
                
                for keyword, weight in keywords.items():
                    if keyword in user_input_lower and keyword in question_lower:
                        score += weight
                
                # General word matching
                query_words = [w for w in user_input_lower.split() if len(w) > 3]
                question_words = question_lower.split()
                
                for word in query_words:
                    if word in question_words:
                        score += 1
                
                if score > best_match_score:
                    best_match_score = score
                    best_match = (question, answer)
            
            if best_match and best_match_score >= 3:
                response = f"❓ {best_match[0]}\n\n💡 {best_match[1]}"
            else:
                response = "❓ Here are some frequently asked questions:\n\n"
                for i, (q, a) in enumerate(all_faqs[:5], 1):
                    response += f"{i}. {q}\n\n"
                response += "💬 Ask me a specific question for detailed help!"
        
        # ========================================
        # GENERAL FAQ LIST
        # ========================================
        elif user_input_lower in ["faq", "faqs", "show faqs", "list faqs", "all faqs"]:
            faqs = fetch_all_faqs()
            response = "❓ Frequently Asked Questions:\n\n"
            for i, (q, a) in enumerate(faqs[:10], 1):
                response += f"{i}. {q}\n\n"
            response += "💬 Ask me any specific question from above!"
        
        # ========================================
        # FALLBACK
        # ========================================
        else:
            response = f"Hello {customer_name}! 👋\n\n"
            response += "I can help you with:\n\n"
            response += "💰 Account balance\n"
            response += "📊 Recent transactions\n"
            response += "📋 Account details\n"
            response += "❓ Banking FAQs (PIN reset, customer care, cards, loans, etc.)\n\n"
            response += "What would you like to know?"

        save_chat_message(customer_id, response, "bot", session_id)

        return jsonify({
            "success": True,
            "response": response,
            "session_id": session_id,
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })

    except Exception as e:
        print(f"Chat error: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/chat/history', methods=['POST'])
def get_history():
    try:
        data = request.json
        customer_id = data.get('customer_id')
        session_id = data.get('session_id')
        
        if not customer_id or not session_id:
            return jsonify({
                "success": False,
                "error": "customer_id and session_id required"
            }), 400
        
        history = get_chat_history(customer_id, session_id)
        chat_list = []
        
        for message, sender, timestamp in history:
            if sender != "system":
                chat_list.append({
                    "message": message,
                    "sender": sender,
                    "timestamp": timestamp
                })
        
        return jsonify({
            "success": True,
            "history": chat_list,
            "count": len(chat_list)
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/logout', methods=['POST'])
def logout():
    try:
        data = request.json
        customer_id = data.get('customer_id')
        session_id = data.get('session_id')
        
        if not customer_id or not session_id:
            return jsonify({
                "success": False,
                "error": "customer_id and session_id required"
            }), 400
        
        save_chat_message(customer_id, "User logged out", "system", session_id)
        
        return jsonify({
            "success": True,
            "message": "Logged out successfully"
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

# ========================================
# ERROR HANDLERS
# ========================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "success": False,
        "error": "Endpoint not found"
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "success": False,
        "error": "Internal server error"
    }), 500

# ========================================
# RUN SERVER
# ========================================

if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("🚀 BANKING CHATBOT API - SMART FAQ ANSWERING")
    print("=" * 70)
    print(f"📍 Server: http://localhost:5000")
    print(f"💚 Health: http://localhost:5000/health")
    print(f"📝 CORS: Enabled for React")
    print(f"🧠 Smart FAQ matching enabled")
    print("")
    print("📚 Endpoints:")
    print("   GET  / (home page)")
    print("   GET  /health")
    print("   GET  /customers")
    print("   POST /login")
    print("   POST /chat          ← Smart FAQ Answering!")
    print("   POST /chat/history")
    print("   POST /logout")
    print("")
    print("👥 Test: Customer IDs 1-5")
    print("🔐 Current session history only")
    print("=" * 70 + "\n")
    
    app.run(debug=True, port=5000, host='0.0.0.0')
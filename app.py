from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = "expense_tracker"


# Database Setup
def init_db():
    conn = sqlite3.connect("expenses.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT DEFAULT 'user'
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        category TEXT,
        amount REAL,
        description TEXT
    )
    """)

    try:
        cur.execute("ALTER TABLE expenses ADD COLUMN expense_date TEXT")
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()


init_db()

# Home
@app.route('/')
def home():
    return render_template('login.html')


# Register
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("expenses.db")
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        )

        user = cur.fetchone()

        if user:
            conn.close()
            return "Username already exists. Please choose another username."

        hashed_password = generate_password_hash(password)

        cur.execute(
            "INSERT INTO users(username, password) VALUES(?, ?)",
            (username, hashed_password)
        )

        conn.commit()
        conn.close()

        return redirect('/')

    return render_template('register.html')


# Login
@app.route('/login', methods=['POST'])
def login():

    username = request.form['username']
    password = request.form['password']

    conn = sqlite3.connect("expenses.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM users WHERE username=?",
        (username,)
    )

    user = cur.fetchone()

    conn.close()

    if user and check_password_hash(user[2], password):

        session['user_id'] = user[0]
        session['username'] = user[1]
        session['role'] = user[3]

        if session['role'] == "admin":
            return redirect('/admin')

        return redirect('/dashboard')

    return "Invalid Login"


# Admin Dashboard
@app.route('/admin')
def admin():

    if 'role' not in session:
        return redirect('/')

    if session['role'] != "admin":
        return "Access Denied"

    conn = sqlite3.connect("expenses.db")
    cur = conn.cursor()

    cur.execute("SELECT id, username, role FROM users")

    users = cur.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        users=users
    )


# Dashboard
@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect('/')

    conn = sqlite3.connect("expenses.db")
    cur = conn.cursor()

    # All expenses
    cur.execute(
        "SELECT * FROM expenses WHERE user_id=?",
        (session['user_id'],)
    )
    expenses = cur.fetchall()

    # Total Expense
    cur.execute(
        "SELECT SUM(amount) FROM expenses WHERE user_id=?",
        (session['user_id'],)
    )
    total = cur.fetchone()[0]

    if total is None:
        total = 0

    # Total Transactions
    cur.execute(
        "SELECT COUNT(*) FROM expenses WHERE user_id=?",
        (session['user_id'],)
    )
    transactions = cur.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        expenses=expenses,
        total=total,
        transactions=transactions
    )

# Add Expense
@app.route('/add', methods=['POST'])
def add_expense():

    if 'user_id' not in session:
        return redirect('/')

    category = request.form['category']
    amount = request.form['amount']
    description = request.form['description']
    expense_date = request.form['expense_date']

    conn = sqlite3.connect("expenses.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO expenses
    (user_id, category, amount, description, expense_date)
    VALUES (?, ?, ?, ?, ?)
""", (
    session['user_id'],
    category,
    amount,
    description,
    expense_date
))

    conn.commit()
    conn.close()

    return redirect('/dashboard')


# Edit Expense
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_expense(id):

    if 'user_id' not in session:
        return redirect('/')

    conn = sqlite3.connect("expenses.db")
    cur = conn.cursor()

    if request.method == 'POST':

        category = request.form['category']
        amount = request.form['amount']
        description = request.form['description']
        expense_date = request.form['expense_date']

        cur.execute("""
    UPDATE expenses
    SET category=?, amount=?, description=?, expense_date=?
    WHERE id=? AND user_id=?
""", (
    category,
    amount,
    description,
    expense_date,
    id,
    session['user_id']
))
        conn.commit()
        conn.close()

        return redirect('/dashboard')

    cur.execute(
        "SELECT * FROM expenses WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )

    expense = cur.fetchone()

    conn.close()

    if expense is None:
        return "Expense not found"

    return render_template(
        'edit_expenses.html',
        expense=expense
    )


# Delete Expense
@app.route('/delete/<int:id>')
def delete_expense(id):

    if 'user_id' not in session:
        return redirect('/')

    conn = sqlite3.connect("expenses.db")
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM expenses WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )

    conn.commit()
    conn.close()

    return redirect('/dashboard')


# Logout
@app.route('/logout')
def logout():

    session.clear()

    return redirect('/')


if __name__ == "__main__":
    app.run(debug=True)
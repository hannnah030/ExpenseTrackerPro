from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = "expense_tracker_secret"


def init_db():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        category TEXT,
        description TEXT,
        amount REAL,
        date TEXT
    )
    """)

    conn.commit()
    conn.close()


@app.route('/')
def home():
    return redirect('/login')


@app.route('/register')
def register():
    return render_template("register.html")


@app.route('/register_user', methods=['POST'])
def register_user():

    username = request.form['username']
    password = generate_password_hash(
request.form['password']
)

    try:
        conn = sqlite3.connect("expenses.db")
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users(username,password) VALUES (?,?)",
            (username, password)
        )

        conn.commit()
        conn.close()

        return redirect('/login')

    except:
        return "Username already exists"


@app.route('/login')
def login():
    return render_template("login.html")


@app.route('/authenticate', methods=['POST'])
def authenticate():

    username = request.form['username']
    password = request.form['password']

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute(
    "SELECT * FROM users WHERE username=?",
    (username,)
)

    user = cursor.fetchone()

    conn.close()

    if user and check_password_hash(user[2], password):
        session['user_id'] = user[0]
        session['username'] = user[1]
        return redirect('/dashboard')

    return "Invalid Username or Password"



   
@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect('/login')

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM expenses WHERE user_id=?",
        (session['user_id'],)
    )

    expenses = cursor.fetchall()

    cursor.execute("""
    SELECT category, SUM(amount)
    FROM expenses
    WHERE user_id=?
    GROUP BY category
    """,
    (session['user_id'],))

    summary = cursor.fetchall()

    conn.close()

    total = sum(row[4] for row in expenses)

    return render_template(
        "dashboard.html",
        expenses=expenses,
        total=total,
        username=session['username'],
        summary=summary
    )


@app.route('/add', methods=['POST'])
def add_expense():

    if 'user_id' not in session:
        return redirect('/login')

    category = request.form['category']
    description = request.form['description']
    amount = float(request.form['amount'])

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO expenses(
        user_id,
        category,
        description,
        amount,
        date
    )
    VALUES (?,?,?,?,?)
    """,
    (
        session['user_id'],
        category,
        description,
        amount,
        datetime.now().strftime("%Y-%m-%d")
    ))

    conn.commit()
    conn.close()

    return redirect('/dashboard')

@app.route('/edit/<int:id>')
def edit(id):

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM expenses WHERE id=?",
        (id,)
    )

    expense = cursor.fetchone()

    conn.close()

    return render_template(
        "edit.html",
        expense=expense
    )

@app.route('/update/<int:id>', methods=['POST'])
def update(id):

    category = request.form['category']
    description = request.form['description']
    amount = request.form['amount']

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE expenses
    SET category=?,
        description=?,
        amount=?
    WHERE id=?
    """,
    (
        category,
        description,
        amount,
        id
    ))

    conn.commit()
    conn.close()

    return redirect('/dashboard')


@app.route('/delete/<int:id>')
def delete_expense(id):

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM expenses WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect('/dashboard')


@app.route('/delete_all')
def delete_all():

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM expenses WHERE user_id=?",
        (session['user_id'],)
    )

    conn.commit()
    conn.close()

    return redirect('/dashboard')

@app.route('/calculate', methods=['POST'])
def calculate():

    if 'user_id' not in session:
        return redirect('/login')

    from_date = request.form['from_date']

    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT SUM(amount)
    FROM expenses
    WHERE user_id=? AND date>=?
    """,
    (
        session['user_id'],
        from_date
    ))

    result = cursor.fetchone()[0]

    conn.close()

    if result is None:
        result = 0

    return render_template(
        "result.html",
        total=result,
        from_date=from_date
    )


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
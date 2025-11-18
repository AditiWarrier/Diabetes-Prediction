from flask import Flask, render_template, request, redirect, url_for, session, g, flash
import sqlite3
import os
import numpy as np
import pickle
from werkzeug.security import generate_password_hash, check_password_hash
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'users.db')
MODEL_PATH = os.path.join(BASE_DIR, 'model.pkl')

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # secure random key

# ---------- Database ----------
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    db.commit()

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

with app.app_context():
    init_db()

# ---------- Load ML model ----------
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"Model file not found at {MODEL_PATH}. Place your model.pkl there.")
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)

# ---------- Risk interpretation ----------
def interpret_risk(prob):
    p = float(prob)
    if p <= 0.30:
        return ("Low Risk", "Probability is low. Maintain a healthy diet, regular exercise, and periodic checkups.")
    elif p <= 0.60:
        return ("Medium Risk", "Moderate probability. Monitor blood sugar, improve diet and activity, and visit a healthcare professional.")
    else:
        return ("High Risk", "High probability. Consult a doctor soon, get diagnostic tests (e.g., HbA1c), and follow medical advice.")

# ---------- Auth routes ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        username = request.form.get('username').strip()
        email = request.form.get('email').strip().lower()
        password = request.form.get('password')

        if not username or not email or not password:
            flash("Please fill all fields", "warning")
            return render_template('register.html')

        hashed = generate_password_hash(password)
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                           (username, email, hashed))
            db.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Username or email already exists.", "danger")
            return render_template('register.html')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        email = request.form.get('email').strip().lower()
        password = request.form.get('password')

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash("Logged in successfully.", "success")
            return redirect(url_for('home'))
        else:
            flash("Invalid credentials.", "danger")
            return render_template('login.html')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('landing'))

# ---------- Pages ----------
@app.route('/')
def landing():
    if 'user_id' in session:
        return redirect(url_for('home'))
    return render_template('landing.html')

@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('landing'))
    return render_template('home.html', username=session.get('username'))

@app.route('/about')
def about():
    if 'user_id' not in session:
        return redirect(url_for('landing'))
    return render_template('about.html')

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if 'user_id' not in session:
        return redirect(url_for('landing'))

    if request.method == 'GET':
        return render_template('index.html')

    try:
        pregnancies = float(request.form['pregnancies'])
        glucose = float(request.form['glucose'])
        bp = float(request.form['bp'])
        skinthickness = float(request.form['skinthickness'])
        insulin = float(request.form['insulin'])
        bmi = float(request.form['bmi'])
        dpf = float(request.form['dpf'])
        age = float(request.form['age'])

        features = np.array([[pregnancies, glucose, bp, skinthickness, insulin, bmi, dpf, age]])
        try:
            proba = model.predict_proba(features)[0][1]
        except Exception:
            pred_class = int(model.predict(features)[0])
            proba = float(pred_class)

        pred_class = int(model.predict(features)[0])
        result = 'Diabetic' if pred_class == 1 else 'Not Diabetic'
        risk_label, advice = interpret_risk(proba)
        probability_percent = round(proba * 100, 2)

        return render_template('result.html',
                               result=result,
                               probability=probability_percent,
                               risk=risk_label,
                               advice=advice)

    except Exception as e:
        return render_template('result.html', result=f"Error: {e}", probability=None, risk=None, advice=None)

# ---------- Run ----------
if __name__ == '__main__':
    app.run(debug=True)

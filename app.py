
#     app.run(debug=True)
from flask import Flask, render_template, request, redirect, session, flash, url_for, jsonify, send_from_directory
import sqlite3
import os
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_cors import CORS

# Import your captioning functions and models
from captions import extract_features_new, generate_caption_beam_search, model, wordtoix, ixtoword, max_length
from flask_cors import CORS

# Initialize your app



# Flask setup
app = Flask(__name__)
CORS(app)
app.secret_key = "secret_key"
app.wsgi_app = ProxyFix(app.wsgi_app)

# Enable CORS (for mobile app)
CORS(app)

# Upload folder
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------- Database Setup ----------
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------- Utility ----------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ---------- Web Routes ----------
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/signup")
def signup_page():
    return render_template("signup.html")

@app.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()
    conn.close()
    
    if user:
        session["user"] = username
        return redirect("/oct")
    else:
        flash("Invalid credentials! Try again.")
        return redirect("/login")

@app.route("/signup", methods=["POST"])
def signup():
    username = request.form["username"]
    password = request.form["password"]
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        session["user"] = username
        return redirect("/oct")
    except sqlite3.IntegrityError:
        flash("Username already exists! Try again.")
        return redirect("/signup")

@app.route("/oct")
def oct_page():
    if "user" in session:
        return render_template("oct.html", user=session["user"])
    return redirect("/login")

@app.route("/upload", methods=["POST"])
def upload_image():
    if "user" not in session:
        return redirect("/login")

    file = request.files.get("file")
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(save_path)

        # Generate caption
        feature = extract_features_new(save_path)
        caption = generate_caption_beam_search(model, feature, wordtoix, ixtoword, max_length, beam_index=3)

        return render_template("oct.html", user=session["user"], image_path=save_path, caption=caption)

    flash("Invalid file or no file uploaded.")
    return redirect("/oct")

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ---------- API Routes (for Mobile App) ----------
@app.route("/api/signup", methods=["POST"])
def api_signup():
    data = request.get_json()
    username = data["username"]
    password = data["password"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        return jsonify({"status": "success", "message": "Signup successful"})
    except sqlite3.IntegrityError:
        return jsonify({"status": "error", "message": "Username already exists"})

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json()
    username = data["username"]
    password = data["password"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()

    if user:
        return jsonify({"status": "success", "username": username})
    return jsonify({"status": "error", "message": "Invalid credentials"})

@app.route("/api/upload", methods=["POST"])
def api_upload():
    file = request.files.get("file")
    if not file or not allowed_file(file.filename):
        return jsonify({"status": "error", "message": "Invalid file"})

    filename = secure_filename(file.filename)
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(save_path)

    # Generate caption
    feature = extract_features_new(save_path)
    caption = generate_caption_beam_search(model, feature, wordtoix, ixtoword, max_length, beam_index=3)

    return jsonify({
        "status": "success",
        "caption": caption,
        "image_url": f"http://10.18.109.126:5000/uploads/{filename}"

    })

# ---------- Run Server ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)


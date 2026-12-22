import os, secrets, hashlib, smtplib
from email.message import EmailMessage
from functools import wraps
import psycopg2, psycopg2.extras
from dotenv import load_dotenv
from werkzeug.exceptions import HTTPException
from flask import Flask, jsonify, request, session, render_template
from werkzeug.security import generate_password_hash, check_password_hash
from model import SpamModel

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/spamshield")
model = SpamModel()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def query(sql, params=(), fetch="none"):
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            if fetch == "one":
                return cur.fetchone()
            if fetch == "all":
                return cur.fetchall()
    finally:
        conn.close()


def ensure_tables():
    """Creates any missing tables automatically (safe to run every start)."""
    try:
        query(open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8").read())
    except Exception as e:
        print("DB init skipped:", e)


ensure_tables()


def send_reset_email(to_email, link):
    """Sends the reset email if SMTP_* variables are set in .env. Returns True if sent."""
    host = os.getenv("SMTP_HOST")
    if not host:
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = "Reset your SpamShield AI password"
        msg["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "no-reply@spamshield.local"))
        msg["To"] = to_email
        msg.set_content(f"Click this link to set a new password (valid for 30 minutes):\n\n{link}\n\n"
                        "If you did not ask for this, ignore this email.")
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587"))) as smtp:
            smtp.starttls()
            smtp.login(os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASS", ""))
            smtp.send_message(msg)
        return True
    except Exception as e:
        app.logger.error("Email sending failed: %s", e)
        return False


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if "uid" not in session:
            return jsonify(error="Please log in"), 401
        return fn(*a, **kw)
    return wrapper


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/register")
def register():
    d = request.get_json() or {}
    name, email, pw = d.get("name", "").strip(), d.get("email", "").strip().lower(), d.get("password", "")
    if not name or "@" not in email or len(pw) < 6:
        return jsonify(error="Enter a name, valid email and a password of 6+ characters"), 400
    if query("SELECT id FROM users WHERE email=%s", (email,), "one"):
        return jsonify(error="Email already registered"), 409
    u = query("INSERT INTO users(name,email,password_hash) VALUES(%s,%s,%s) RETURNING id,name,email",
              (name, email, generate_password_hash(pw)), "one")
    session["uid"] = u["id"]
    return jsonify(user=u)


@app.post("/api/login")
def login():
    d = request.get_json() or {}
    u = query("SELECT * FROM users WHERE email=%s", (d.get("email", "").strip().lower(),), "one")
    if not u or not check_password_hash(u["password_hash"], d.get("password", "")):
        return jsonify(error="Invalid email or password"), 401
    session["uid"] = u["id"]
    return jsonify(user={"id": u["id"], "name": u["name"], "email": u["email"]})


@app.post("/api/forgot")
def forgot():
    email = (request.get_json() or {}).get("email", "").strip().lower()
    if "@" not in email:
        return jsonify(error="Enter a valid email address"), 400
    resp = {"message": "If this email is registered, a password reset link has been sent."}
    u = query("SELECT id FROM users WHERE email=%s", (email,), "one")
    if u:
        token = secrets.token_urlsafe(32)
        query("UPDATE password_resets SET used=TRUE WHERE user_id=%s AND used=FALSE", (u["id"],))
        query("INSERT INTO password_resets(user_id,token_hash,expires_at) VALUES(%s,%s,NOW() + INTERVAL '30 minutes')",
              (u["id"], hashlib.sha256(token.encode()).hexdigest()))
        base = os.getenv("BASE_URL") or request.host_url.rstrip("/")
        link = f"{base}/?token={token}"
        print(f"\n=== PASSWORD RESET LINK for {email}: {link}\n")
        if not send_reset_email(email, link):
            resp["reset_link"] = link  # demo mode: no email server configured
    return jsonify(resp)


@app.post("/api/reset")
def reset_password():
    d = request.get_json() or {}
    token, pw = d.get("token", ""), d.get("password", "")
    if len(pw) < 6:
        return jsonify(error="Password must be at least 6 characters"), 400
    row = query("SELECT user_id FROM password_resets WHERE token_hash=%s AND used=FALSE AND expires_at > NOW()",
                (hashlib.sha256(token.encode()).hexdigest(),), "one")
    if not row:
        return jsonify(error="This reset link is invalid or has expired. Please request a new one."), 400
    query("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(pw), row["user_id"]))
    query("UPDATE password_resets SET used=TRUE WHERE user_id=%s", (row["user_id"],))
    return jsonify(ok=True)


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/me")
def me():
    if "uid" not in session:
        return jsonify(user=None)
    u = query("SELECT id,name,email FROM users WHERE id=%s", (session["uid"],), "one")
    return jsonify(user=u)


@app.post("/api/predict")
@login_required
def predict():
    d = request.get_json() or {}
    text, mtype = d.get("message", "").strip(), d.get("type", "email")
    if mtype not in ("email", "sms") or len(text) < 3:
        return jsonify(error="Enter a message to analyze"), 400
    r = model.predict(text)
    query("INSERT INTO predictions(user_id,msg_type,message,is_spam,confidence,reasons) VALUES(%s,%s,%s,%s,%s,%s)",
          (session["uid"], mtype, text, r["is_spam"], r["confidence"], "|".join(r["reasons"])))
    return jsonify(r)


@app.get("/api/history")
@login_required
def history():
    rows = query("SELECT id,msg_type,message,is_spam,confidence::float AS confidence,reasons,"
                 "to_char(created_at,'DD Mon YYYY HH24:MI') AS created_at "
                 "FROM predictions WHERE user_id=%s ORDER BY created_at DESC LIMIT 200",
                 (session["uid"],), "all")
    return jsonify(items=rows)


@app.delete("/api/history/<int:pid>")
@login_required
def delete_one(pid):
    query("DELETE FROM predictions WHERE id=%s AND user_id=%s", (pid, session["uid"]))
    return jsonify(ok=True)


@app.delete("/api/history")
@login_required
def delete_all():
    query("DELETE FROM predictions WHERE user_id=%s", (session["uid"],))
    return jsonify(ok=True)


@app.get("/api/stats")
@login_required
def stats():
    r = query("SELECT COUNT(*) AS total, COUNT(*) FILTER (WHERE is_spam) AS spam, "
              "COUNT(*) FILTER (WHERE msg_type='email') AS email, COUNT(*) FILTER (WHERE msg_type='sms') AS sms "
              "FROM predictions WHERE user_id=%s", (session["uid"],), "one")
    return jsonify(r)


@app.errorhandler(Exception)
def handle_error(e):
    if isinstance(e, HTTPException):
        return e
    app.logger.exception(e)
    return jsonify(error=f"Server error: {e}"), 500


if __name__ == "__main__":
    app.run(debug=True)

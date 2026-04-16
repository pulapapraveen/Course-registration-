
from flask import Flask, render_template, request, redirect, session, flash
from models import db, User, Course, Registration
import os

# ✅ AUTO DETECT TEMPLATE PATH (BEST METHOD)
base_dir = os.path.dirname(os.path.abspath(__file__))
template_path = os.path.join(base_dir, "templates")

app = Flask(__name__, template_folder=template_path)
app.secret_key = "secret123"

# Database config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# ✅ Flask 3 fix
with app.app_context():
    db.create_all()

    # Default admin
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", password="admin", role="admin")
        db.session.add(admin)
        db.session.commit()

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(
            username=request.form["username"],
            password=request.form["password"]
        ).first()

        if user:
            session["user"] = user.username
            session["role"] = user.role
            flash("Login successful!")

            if user.role == "admin":
                return redirect("/admin")
            else:
                return redirect("/dashboard")
        else:
            flash("Invalid credentials!")

    return render_template("login.html")

# ---------------- SIGNUP ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        user = User(
            username=request.form["username"],
            password=request.form["password"],
            role="student"
        )
        db.session.add(user)
        db.session.commit()
        flash("Account created!")
        return redirect("/")

    return render_template("register.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    courses = Course.query.all()
    user = User.query.filter_by(username=session["user"]).first()
    regs = Registration.query.filter_by(user_id=user.id).all()

    return render_template("dashboard.html", courses=courses, regs=regs)

# ---------------- REGISTER COURSE ----------------
@app.route("/register_course/<int:course_id>")
def register_course(course_id):
    if "user" not in session:
        return redirect("/")

    user = User.query.filter_by(username=session["user"]).first()
    course = Course.query.get(course_id)

    enrolled_count = Registration.query.filter_by(
        course_id=course_id, status="enrolled"
    ).count()

    if enrolled_count < course.seats:
        status = "enrolled"
    else:
        status = "waitlist"

    reg = Registration(user_id=user.id, course_id=course_id, status=status)
    db.session.add(reg)
    db.session.commit()

    flash(f"Registered ({status})")
    return redirect("/dashboard")

# ---------------- DROP COURSE ----------------
@app.route("/drop/<int:course_id>")
def drop(course_id):
    if "user" not in session:
        return redirect("/")

    user = User.query.filter_by(username=session["user"]).first()
    reg = Registration.query.filter_by(user_id=user.id, course_id=course_id).first()

    if reg:
        db.session.delete(reg)
        db.session.commit()

        # Auto promote waitlist
        next_user = Registration.query.filter_by(
            course_id=course_id, status="waitlist"
        ).first()

        if next_user:
            next_user.status = "enrolled"
            db.session.commit()

        flash("Course dropped")

    return redirect("/dashboard")

# ---------------- ADMIN ----------------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if "user" not in session or session["role"] != "admin":
        return redirect("/")

    if request.method == "POST":
        course = Course(
            name=request.form["name"],
            seats=int(request.form["seats"])
        )
        db.session.add(course)
        db.session.commit()
        flash("Course added!")

    courses = Course.query.all()
    return render_template("admin.html", courses=courses)

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
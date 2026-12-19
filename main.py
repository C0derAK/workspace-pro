import os
from datetime import datetime, date, timedelta
from functools import wraps
import bcrypt
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "workspace-pro-exec-secret-2026-change-in-prod")
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Cloud-compatible DB (SQLite locally/PythonAnywhere, PostgreSQL on Neon/Render)
db_url = os.environ.get("DATABASE_URL", "sqlite:///workspace_pro.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB for voice notes

db = SQLAlchemy(app)

# -------------------------
# Database Models
# -------------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "is_admin": self.is_admin,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
        }


class PasswordResetRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(180), nullable=False, index=True)
    status = db.Column(db.String(30), default="pending")  # pending | resolved
    requested_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "status": self.status,
            "requested_at": self.requested_at.strftime("%Y-%m-%d %H:%M"),
        }


class PortalSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    brand_title = db.Column(db.String(120), default="Workspace Pro")
    announcement = db.Column(db.String(400), default="Welcome to Workspace Pro — Stay aligned, deliver on time.")

    def to_dict(self):
        return {"brand_title": self.brand_title, "announcement": self.announcement}


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, default="")
    owner_email = db.Column(db.String(180), nullable=False)
    shared_emails = db.Column(db.Text, default="")  # comma-separated emails
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sections = db.relationship("Section", backref="project", cascade="all, delete-orphan", lazy=True)

    def members_list(self):
        emails = {self.owner_email.strip().lower()}
        if self.shared_emails:
            for e in self.shared_emails.split(","):
                if e.strip():
                    emails.add(e.strip().lower())
        return sorted(emails)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "owner_email": self.owner_email,
            "shared_emails": self.shared_emails,
            "members": self.members_list(),
            "created_at": self.created_at.strftime("%Y-%m-%d"),
        }


class Section(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    is_hidden = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)
    tasks = db.relationship("Task", backref="section", cascade="all, delete-orphan", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "title": self.title,
            "is_hidden": self.is_hidden,
            "sort_order": self.sort_order,
        }


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    section_id = db.Column(db.Integer, db.ForeignKey("section.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    due_date = db.Column(db.String(20), default="")  # YYYY-MM-DD
    priority = db.Column(db.String(20), default="Medium")  # High | Medium | Low
    assignee = db.Column(db.String(180), default="")
    status = db.Column(db.String(20), default="To Do")  # To Do | Doing | Done
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def is_lagging(self):
        if self.status == "Done" or not self.due_date:
            return False
        try:
            due = datetime.strptime(self.due_date, "%Y-%m-%d").date()
            return due < date.today()
        except ValueError:
            return False

    def to_dict(self):
        return {
            "id": self.id,
            "section_id": self.section_id,
            "title": self.title,
            "description": self.description,
            "due_date": self.due_date,
            "priority": self.priority,
            "assignee": self.assignee,
            "status": self.status,
            "lagging": self.is_lagging(),
        }


class PersonalItem(db.Model):
    """100% Isolated Private Personal Space tied strictly to user_email."""
    id = db.Column(db.Integer, primary_key=True)
    user_email = db.Column(db.String(180), nullable=False, index=True)
    kind = db.Column(db.String(20), default="todo")  # note | todo
    content = db.Column(db.Text, nullable=False)
    is_done = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "kind": self.kind,
            "content": self.content,
            "is_done": self.is_done,
            "created_at": self.created_at.strftime("%b %d, %H:%M"),
        }


class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_name = db.Column(db.String(120), nullable=False)
    sender_email = db.Column(db.String(180), nullable=False)
    message_text = db.Column(db.Text, default="")
    audio_data = db.Column(db.Text, default="")  # base64 data URL from MediaRecorder
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "sender_name": self.sender_name,
            "sender_email": self.sender_email,
            "message_text": self.message_text,
            "audio_data": self.audio_data,
            "created_at": self.created_at.strftime("%b %d, %H:%M"),
        }


# -------------------------
# Helpers & Decorators
# -------------------------
def hash_pw(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def check_pw(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def get_settings():
    s = PortalSettings.query.first()
    if not s:
        s = PortalSettings()
        db.session.add(s)
        db.session.commit()
    return s


def current_user():
    email = session.get("user_email")
    if not email:
        return None
    return User.query.filter_by(email=email).first()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user():
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        u = current_user()
        if not u or not u.is_admin:
            return jsonify({"error": "Admin privileges required"}), 403
        return f(*args, **kwargs)
    return wrapper


def user_can_access_project(user: User, project: Project) -> bool:
    if user.is_admin:
        return True
    return user.email.lower() in project.members_list()


# -------------------------
# Page Routes
# -------------------------
@app.route("/login")
def login_page():
    if current_user():
        return redirect(url_for("index"))
    settings = get_settings()
    return render_template("login.html", settings=settings)


@app.route("/")
@login_required
def index():
    user = current_user()
    settings = get_settings()
    return render_template("index.html", user=user.to_dict(), settings=settings.to_dict())


# -------------------------
# Auth Routes
# -------------------------
@app.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not name or not email or len(password) < 4:
        return jsonify({"error": "Name, valid email, and password (4+ chars) are required."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    # First user registered automatically gets Admin privileges
    is_first = User.query.count() == 0
    user = User(name=name, email=email, password_hash=hash_pw(password), is_admin=is_first)
    db.session.add(user)
    db.session.commit()

    session.permanent = True
    session["user_email"] = user.email
    return jsonify({"user": user.to_dict(), "is_first_admin": is_first})


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(force=True)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    user = User.query.filter_by(email=email).first()
    if not user or not check_pw(password, user.password_hash):
        return jsonify({"error": "Invalid email or password."}), 401
    session.permanent = True
    session["user_email"] = user.email
    return jsonify({"user": user.to_dict()})


@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/auth/forgot-password", methods=["POST"])
def api_forgot_password():
    data = request.get_json(force=True)
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"error": "Please enter your email address."}), 400
    existing = PasswordResetRequest.query.filter_by(email=email, status="pending").first()
    if not existing:
        db.session.add(PasswordResetRequest(email=email, status="pending"))
        db.session.commit()
    return jsonify({"message": "Reset request submitted! Your Admin can now set a temporary password."})


# -------------------------
# Admin Governance Routes
# -------------------------
@app.route("/api/admin/overview", methods=["GET"])
@login_required
@admin_required
def api_admin_overview():
    users = [u.to_dict() for u in User.query.order_by(User.created_at.asc()).all()]
    resets = [r.to_dict() for r in PasswordResetRequest.query.filter_by(status="pending").order_by(PasswordResetRequest.requested_at.desc()).all()]
    settings = get_settings().to_dict()
    return jsonify({"users": users, "resets": resets, "settings": settings})


@app.route("/api/admin/users/<int:user_id>/toggle-role", methods=["POST"])
@login_required
@admin_required
def api_admin_toggle_role(user_id):
    u = db.session.get(User, user_id)
    if not u:
        return jsonify({"error": "User not found"}), 404
    if u.id == current_user().id:
        return jsonify({"error": "You cannot demote yourself."}), 400
    u.is_admin = not u.is_admin
    db.session.commit()
    return jsonify({"user": u.to_dict()})


@app.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@login_required
@admin_required
def api_admin_delete_user(user_id):
    u = db.session.get(User, user_id)
    if not u:
        return jsonify({"error": "User not found"}), 404
    if u.id == current_user().id:
        return jsonify({"error": "You cannot delete your own account."}), 400
    db.session.delete(u)
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/admin/resets/<int:reset_id>/resolve", methods=["POST"])
@login_required
@admin_required
def api_admin_resolve_reset(reset_id):
    data = request.get_json(force=True)
    temp_pw = (data.get("temp_password") or "Temp@1234").strip()
    req = db.session.get(PasswordResetRequest, reset_id)
    if not req:
        return jsonify({"error": "Request not found"}), 404
    u = User.query.filter_by(email=req.email).first()
    if u:
        u.password_hash = hash_pw(temp_pw)
    req.status = "resolved"
    db.session.commit()
    return jsonify({"ok": True, "email": req.email, "temp_password": temp_pw})


@app.route("/api/admin/settings", methods=["PUT"])
@login_required
@admin_required
def api_admin_update_settings():
    data = request.get_json(force=True)
    s = get_settings()
    if "brand_title" in data and data["brand_title"].strip():
        s.brand_title = data["brand_title"].strip()
    if "announcement" in data:
        s.announcement = data["announcement"].strip()
    db.session.commit()
    return jsonify({"settings": s.to_dict()})


# -------------------------
# Dashboard & Projects
# -------------------------
@app.route("/api/dashboard", methods=["GET"])
@login_required
def api_dashboard():
    u = current_user()
    all_projects = Project.query.order_by(Project.created_at.desc()).all()
    accessible = [p for p in all_projects if user_can_access_project(u, p)]

    total_tasks = 0
    done_tasks = 0
    lagging_tasks = 0
    projects_data = []

    for p in accessible:
        sec_list = []
        p_total = 0
        p_done = 0
        for s in sorted(p.sections, key=lambda x: (x.sort_order, x.id)):
            t_list = [t.to_dict() for t in sorted(s.tasks, key=lambda x: x.id)]
            for td in t_list:
                p_total += 1
                total_tasks += 1
                if td["status"] == "Done":
                    p_done += 1
                    done_tasks += 1
                if td["lagging"]:
                    lagging_tasks += 1
            sec_dict = s.to_dict()
            sec_dict["tasks"] = t_list
            sec_list.append(sec_dict)
        pd = p.to_dict()
        pd["sections"] = sec_list
        pd["completion"] = round((p_done / p_total) * 100) if p_total else 0
        projects_data.append(pd)

    kpis = {
        "completion_pct": round((done_tasks / total_tasks) * 100) if total_tasks else 0,
        "active_workspaces": len(accessible),
        "lagging_count": lagging_tasks,
        "total_tasks": total_tasks,
    }
    return jsonify({"projects": projects_data, "kpis": kpis, "settings": get_settings().to_dict()})


@app.route("/api/projects", methods=["POST"])
@login_required
def api_create_project():
    u = current_user()
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Project name is required"}), 400
    p = Project(
        name=name,
        description=(data.get("description") or "").strip(),
        owner_email=u.email,
        shared_emails=(data.get("shared_emails") or "").strip(),
    )
    db.session.add(p)
    db.session.flush()
    db.session.add(Section(project_id=p.id, title="Phase 1: Planning", sort_order=0))
    db.session.commit()
    return jsonify({"project": p.to_dict()}), 201


@app.route("/api/projects/<int:project_id>", methods=["PUT", "DELETE"])
@login_required
def api_project_detail(project_id):
    u = current_user()
    p = db.session.get(Project, project_id)
    if not p or not user_can_access_project(u, p):
        return jsonify({"error": "Project not found"}), 404
    if request.method == "DELETE":
        db.session.delete(p)
        db.session.commit()
        return jsonify({"ok": True})
    data = request.get_json(force=True)
    if "name" in data and data["name"].strip():
        p.name = data["name"].strip()
    if "description" in data:
        p.description = data["description"].strip()
    if "shared_emails" in data:
        p.shared_emails = data["shared_emails"].strip()
    db.session.commit()
    return jsonify({"project": p.to_dict()})


# -------------------------
# Sections
# -------------------------
@app.route("/api/projects/<int:project_id>/sections", methods=["POST"])
@login_required
def api_create_section(project_id):
    u = current_user()
    p = db.session.get(Project, project_id)
    if not p or not user_can_access_project(u, p):
        return jsonify({"error": "Project not found"}), 404
    data = request.get_json(force=True)
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Section title is required"}), 400
    s = Section(project_id=p.id, title=title, sort_order=len(p.sections))
    db.session.add(s)
    db.session.commit()
    return jsonify({"section": s.to_dict()}), 201


@app.route("/api/sections/<int:section_id>", methods=["PUT", "DELETE"])
@login_required
def api_section_detail(section_id):
    u = current_user()
    s = db.session.get(Section, section_id)
    if not s or not user_can_access_project(u, s.project):
        return jsonify({"error": "Section not found"}), 404
    if request.method == "DELETE":
        db.session.delete(s)
        db.session.commit()
        return jsonify({"ok": True})
    data = request.get_json(force=True)
    if "title" in data and data["title"].strip():
        s.title = data["title"].strip()
    if "is_hidden" in data:
        s.is_hidden = bool(data["is_hidden"])
    db.session.commit()
    return jsonify({"section": s.to_dict()})


# -------------------------
# Tasks
# -------------------------
@app.route("/api/sections/<int:section_id>/tasks", methods=["POST"])
@login_required
def api_create_task(section_id):
    u = current_user()
    s = db.session.get(Section, section_id)
    if not s or not user_can_access_project(u, s.project):
        return jsonify({"error": "Section not found"}), 404
    data = request.get_json(force=True)
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Task title is required"}), 400
    t = Task(
        section_id=s.id,
        title=title,
        description=(data.get("description") or "").strip(),
        due_date=(data.get("due_date") or "").strip(),
        priority=data.get("priority") or "Medium",
        assignee=(data.get("assignee") or "").strip().lower(),
        status=data.get("status") or "To Do",
    )
    db.session.add(t)
    db.session.commit()
    return jsonify({"task": t.to_dict()}), 201


@app.route("/api/tasks/<int:task_id>", methods=["PUT", "DELETE"])
@login_required
def api_task_detail(task_id):
    u = current_user()
    t = db.session.get(Task, task_id)
    if not t or not user_can_access_project(u, t.section.project):
        return jsonify({"error": "Task not found"}), 404
    if request.method == "DELETE":
        db.session.delete(t)
        db.session.commit()
        return jsonify({"ok": True})
    data = request.get_json(force=True)
    for field in ["title", "description", "due_date", "priority", "assignee", "status"]:
        if field in data:
            setattr(t, field, (data[field] or "").strip() if isinstance(data[field], str) else data[field])
    db.session.commit()
    return jsonify({"task": t.to_dict()})


# -------------------------
# Private Personal Space (100% Isolated)
# -------------------------
@app.route("/api/personal", methods=["GET", "POST"])
@login_required
def api_personal():
    u = current_user()
    if request.method == "GET":
        items = PersonalItem.query.filter_by(user_email=u.email).order_by(PersonalItem.created_at.desc()).all()
        return jsonify({"items": [i.to_dict() for i in items]})
    data = request.get_json(force=True)
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"error": "Content cannot be empty"}), 400
    item = PersonalItem(user_email=u.email, kind=data.get("kind") or "todo", content=content)
    db.session.add(item)
    db.session.commit()
    return jsonify({"item": item.to_dict()}), 201


@app.route("/api/personal/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def api_personal_detail(item_id):
    u = current_user()
    item = PersonalItem.query.filter_by(id=item_id, user_email=u.email).first()
    if not item:
        return jsonify({"error": "Item not found"}), 404
    if request.method == "DELETE":
        db.session.delete(item)
        db.session.commit()
        return jsonify({"ok": True})
    data = request.get_json(force=True)
    if "is_done" in data:
        item.is_done = bool(data["is_done"])
    if "content" in data and data["content"].strip():
        item.content = data["content"].strip()
    db.session.commit()
    return jsonify({"item": item.to_dict()})


# -------------------------
# Team Chat (Text & Voice Notes)
# -------------------------
@app.route("/api/chat", methods=["GET", "POST"])
@login_required
def api_chat():
    u = current_user()
    if request.method == "GET":
        msgs = ChatMessage.query.order_by(ChatMessage.created_at.asc()).limit(150).all()
        return jsonify({"messages": [m.to_dict() for m in msgs]})
    data = request.get_json(force=True)
    text = (data.get("message_text") or "").strip()
    audio = data.get("audio_data") or ""
    if not text and not audio:
        return jsonify({"error": "Message or voice note required"}), 400
    m = ChatMessage(sender_name=u.name, sender_email=u.email, message_text=text, audio_data=audio)
    db.session.add(m)
    db.session.commit()
    return jsonify({"message": m.to_dict()}), 201


@app.route("/api/chat/clear", methods=["DELETE"])
@login_required
@admin_required
def api_chat_clear():
    ChatMessage.query.delete()
    db.session.commit()
    return jsonify({"ok": True})


with app.app_context():
    db.create_all()
    get_settings()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

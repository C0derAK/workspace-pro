# 🚀 Workspace Pro

**Executive Workspace, Project Collaboration & Team Communication Platform**

Workspace Pro is a full-stack, multi-user project management and team collaboration web application built with **Python (Flask)**, **SQLAlchemy ORM**, **bcrypt**, and responsive **Tailwind CSS**. It combines role-based workspace governance, structured phase/task tracking with automatic overdue ("Lagging") detection, an isolated private personal space, built-in team chat with browser-native voice notes, multi-theme UI customization, and an integrated 5-game Break Room.

---

## ✨ Key Features

### 1. Authentication & Admin Governance

* **Multi-User Accounts:** Secure registration and login with `bcrypt` password hashing and 30-day persistent `HttpOnly` (`SameSite=Lax`) session cookies.
* **Automatic Admin Bootstrapping:** The very first registered account automatically receives Admin privileges (`is_admin = True`)—no manual database seeding required.
* **Admin-Assisted Password Reset:** Locked-out users submit reset requests via the **Forgot PW** tab; Admins review pending requests and assign temporary passwords with one click.
* **User & Role Management:** Promote teammates to Admin, demote Admins, or remove accounts (with built-in protection against self-demotion and self-deletion).
* **Portal Branding CMS:** Dynamically update the portal's brand title and top announcement banner directly from the UI.

### 2. Project, Section & Deliverable Management

* **Shared Workspaces:** Create projects and share access with teammates using comma-separated email lists; access control is enforced server-side on every API route.
* **Structured Sections (Phases):** Organize projects into phases using a custom in-app modal; supports adding, hiding/unhiding (archiving), toggling archived view, and deleting sections.
* **Task & Deliverable Tracking:** Add tasks with titles, descriptions, due dates, priority badges (`High`, `Medium`, `Low`), and auto-populated assignee dropdowns drawn from workspace members.
* **Workflow & Automatic Lagging Detection:** Switch tasks between `To Do`, `Doing`, and `Done`; any unfinished task past its due date is automatically flagged with a pulsing red **`LAGGING`** badge.
* **Executive KPI Cards & Multi-Filter Bar:** Real-time dashboard metrics for overall completion %, active workspaces, and overdue counts, paired with instant filtering by keyword, priority, assignee, or status (including **Lagging Only**).

### 3. Private Personal Space

* **100% Email-Isolated Storage:** Dedicated slide-over sidebar for private notes and personal to-dos strictly scoped to `session['user_email']`. Invisible to Admins and project teammates.

### 4. Team Communication (Text & Voice Notes)

* **Built-In Team Chat:** Live team message feed with a pinned bottom composer inside a viewport-locked layout (`h-screen overflow-hidden`).
* **Browser Voice Recording:** Record and send playable audio voice notes directly from the microphone using the native **MediaRecorder API** (stored as base64 data URLs) with zero third-party dependencies.
* **Admin Chat Moderation:** Dedicated Admin-only **Clear Chat** endpoint (`DELETE /api/chat/clear`) to wipe chat history and voice notes securely.

### 5. UI Themes & Stress-Relief Break Room

* **3 Persistent Theme Modes:** Switch seamlessly between **Executive** (Navy/Slate), **Dark**, and **Light** themes saved in `localStorage`, with explicit `color-scheme` and dropdown option contrast fixes.
* **5 Built-In Mini-Games:** Interactive Break Room modal featuring **Tic-Tac-Toe** (vs. Bot), **Memory Card Match**, **Snake**, **2048 Mini**, and a millisecond **Reaction Time Test**.
* **Cloud & Mobile Ready:** Responsive Tailwind CSS layout that adapts to desktop and mobile browsers, supporting **SQLite** locally/on PythonAnywhere and **PostgreSQL** (Neon/Render) via `DATABASE_URL`.

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.12+, Flask 3.x, RESTful JSON API |
| **Database & ORM** | Flask-SQLAlchemy (SQLite / PostgreSQL) |
| **Security & Auth** | `bcrypt`, HttpOnly Session Cookies, RBAC |
| **Frontend** | HTML5, Tailwind CSS (CDN), Vanilla JavaScript |
| **Media & Hosting** | Browser MediaRecorder API, Gunicorn, `python-dotenv`, PythonAnywhere |

---

## 📂 Project Structure

```text
workspace-pro/
├── main.py                 # Flask app, SQLAlchemy models & REST API routes
├── requirements.txt        # Python dependencies
├── .gitignore              # Keeps venv, DB, and .env out of Git
└── templates/
    ├── login.html          # Glassmorphic Sign In / Register / Forgot PW UI
    └── index.html          # Main dashboard, chat, personal space & break room
```

---

## ⚡ Quick Start (Run Locally)

1. **Clone the repository:**

   ```bash
   git clone https://github.com/<your-username>/workspace-pro.git
   cd workspace-pro
   ```

2. **Create and activate a virtual environment:**

   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\activate
   # macOS / Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**

   ```bash
   python main.py
   ```

5. Open **`http://localhost:5000`** in your browser *(use `localhost` so the browser allows microphone access for voice notes)*. **Register your own account first** to automatically receive **Admin** privileges.

---

## ☁️ Deployment

* **PythonAnywhere (Free HTTPS Hosting):** Upload/clone the repo into `/home/<username>/workspace-pro`, create a virtualenv with `requirements.txt`, point the WSGI config to `from main import app as application`, and click **Reload**. Always share the `https://` URL so voice notes work on desktop and mobile.
* **PostgreSQL (Neon / Render):** Set the `DATABASE_URL` environment variable; `main.py` automatically normalizes legacy `postgres://` prefixes to `postgresql://`.

---

## 📄 License

This project is open source and available for personal and educational use.

Step-by-Step: Push Workspace Pro to GitHub

Follow these steps to safely upload your workspace-pro project to GitHub without accidentally pushing your local database, virtual environment, or secrets.

Step 1: Create a .gitignore File

Inside your workspace-pro/ folder, create a file named .gitignore and paste this inside:

# Virtual environment
venv/
.venv/
env/

# Python cache
__pycache__/
*.pyc
*.pyo

# Database & environment secrets
*.db
*.sqlite3
.env

# OS & editor files
.DS_Store
Thumbs.db
.vscode/

Step 2: Create a New Repository on GitHub

Log in to github.com.

Click the + icon (top right) → New repository.

Name it workspace-pro.

Leave "Add a README file" unchecked (since you already have README.md).

Click Create repository.

Copy the repository URL shown on screen (e.g., https://github.com/<your-username>/workspace-pro.git).

Step 3: Initialize Git & Push Your Code

Open a terminal (PowerShell, Command Prompt, or VS Code Terminal) inside your workspace-pro folder and run these commands one by one:

git init
git add .
git commit -m "Initial commit: Workspace Pro full-stack app"
git branch -M main
git remote add origin https://github.com/<your-username>/workspace-pro.git
git push -u origin main

(If Git asks for a password when pushing over HTTPS, use a GitHub Personal Access Token instead of your account password, or sign in via the GitHub Credential Manager popup.)

Step 4: Updating Your Repo Later

Whenever you make changes to main.py, templates/index.html, or README.md, push the updates with:

git add .
git commit -m "Describe your update here"
git push

Step 5 (Bonus): Sync GitHub to PythonAnywhere

Instead of uploading .zip files every time you update your app, you can pull directly from GitHub in your PythonAnywhere Bash console:

cd ~/workspace-pro
git pull origin main

Then click the green Reload button on the PythonAnywhere Web tab.

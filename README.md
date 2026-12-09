# BugFlow &mdash; Intelligent Software Defect Tracker System

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0.3-brightgreen.svg)](https://palletsprojects.com/p/flask/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-blue.svg)](https://www.sqlite.org/)
[![Bootstrap](https://img.shields.io/badge/Frontend-Bootstrap%205-purple.svg)](https://getbootstrap.com/)
[![AI Powered](https://img.shields.io/badge/AI%20Defect%20Assistant-TF--IDF%20%7C%20NLP-orange.svg)]()
[![Tests](https://img.shields.io/badge/Tests-11%20Passed%20(100%25)-success.svg)]()

---

## 📋 Executive Overview

**BugFlow** is a full-featured, enterprise-grade Intelligent Software Defect Tracker and Bug Management System built with **Python Flask**, **SQLite (SQLAlchemy ORM)**, **Bootstrap 5**, and an **Embedded AI Defect Intelligence Assistant**.

The system completely satisfies and unifies **Milestone 1**, **Milestone 2**, and **Milestone 3** into a cohesive, production-ready platform with zero external dependencies beyond standard Python libraries.

---

## 🚀 One-Click Execution Commands

### Prerequisites
- Python 3.10+ (Current environment: Python 3.12.5)
- Git (Optional for version control)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Initialize Database & Seed Demo Data
Pre-populates the SQLite database (`bugflow.db`) with sample projects, sprints, defects, users for each role, comments, attachments, activity audit trails, and GitHub commits:
```bash
python seed_data.py
```
*(Or on Windows, double-click `run.bat`)*

### 3. Run the Automated Test Suite (11 Tests, 100% Passing)
```bash
pytest tests/test_bugflow.py -v
```
*(Or on Windows, double-click `test.bat`)*

### 4. Launch the Web Application
```bash
python app.py
```
Open your browser at: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 👥 Demo User Accounts & Role-Based Access Control (RBAC)

The application includes pre-configured demo users across all 4 roles. You can use the **Quick Demo Login buttons** on the login page or the **Quick Role Switcher bar** at the top of every page during evaluation.

| Role | Username | Password | Permissions & Responsibilities |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `password123` | Complete system control, user management, project creation, issue deletion, audit logs. |
| **Project Manager** | `pm_sarah` | `password123` | Create projects, create sprints, assign issues to developers, close defects, view audit logs. |
| **Developer** | `dev_alex` | `password123` | View assigned defects, transition issues from `Open` &rarr; `In Progress` &rarr; `Ready for Testing`, link GitHub commits, post comments. |
| **Developer** | `dev_john` | `password123` | Secondary developer for workload allocation and collaboration demonstrations. |
| **Tester (QA)** | `qa_emily` | `password123` | Log defects, upload attachments/crash logs, verify fixes, transition issues to `Resolved`. |

---

## 📦 System Architecture & Directory Layout

```
c:\intelligent bug flow\  (and c:\i tracker\)
│
├── app.py                      # Flask Application Factory, Global Context, and Dashboard routes
├── config.py                   # Central configuration (SQLite URI, upload directories, security keys)
├── models.py                   # SQLAlchemy Models: User, Project, Sprint, Issue, Comment, Attachment, ActivityLog, GitHubCommit
├── auth.py                     # Authentication routes, sessions, @login_required, @role_required
├── issues.py                   # Issue Management: CRUD, state machine workflow transitions, file upload/download
├── sprints.py                  # Sprint Planning: Sprint lifecycles, progress computation, issue allocation
├── api.py                      # Complete REST API (Issues, Sprints, Projects, GitHub Webhook)
├── analytics.py                # Analytics dashboards, Chart.js feeds, Admin user management & audit logs
├── ai_assistant.py             # Intelligent Defect Assistant (Auto-triage, TF-IDF duplicate detection, RCA, QA test generator)
├── seed_data.py                # Realistic database seeder
│
├── static/
│   ├── css/style.css           # Custom styling, status badges, and workflow visual stepper
│   ├── js/main.js              # Client-side helpers, asynchronous AI auto-triage trigger
│   └── uploads/                # Safe filesystem storage for defect attachments
│
├── templates/
│   ├── base.html               # Responsive navigation, session indicator, quick role switch pill
│   ├── login.html              # Modern login page with one-click credential autofill
│   ├── dashboard.html          # Executive Dashboard (Total, Open, In Progress, Resolved counters, recent activity)
│   ├── issues/
│   │   ├── list.html           # Registry with search, multi-filters (Status, Severity, Priority, Module, Sprint)
│   │   ├── create.html         # Defect reporting with "🪄 AI Auto-Fill & Triage" button
│   │   ├── edit.html           # Edit defect attributes with audit log tracking
│   │   └── detail.html         # Master view: Workflow Stepper, Comments, Attachments, GitHub Commits, AI Copilot, Audit Log
│   ├── sprints/
│   │   └── list.html           # Sprint iteration board, completion progress bars, issue backlog
│   ├── analytics/
│   │   └── index.html          # Chart.js visualization: Status, Severity, Module, Priority, and Developer Workload
│   ├── admin/
│   │   ├── users.html          # User creation and dynamic role switching
│   │   ├── projects.html       # Project portfolio management
│   │   └── audit_log.html      # Chronological enterprise audit history
│   └── ai/
│       └── assistant.html      # Standalone AI Defect Intelligence workbench
│
├── tests/
│   ├── __init__.py
│   └── test_bugflow.py         # 11 comprehensive automated unit & functional tests
│
├── .github/
│   └── workflows/ci.yml        # GitHub Actions CI/CD Pipeline
├── requirements.txt            # Python dependencies
├── run.bat                     # Windows execution launcher
├── test.bat                    # Windows test launcher
└── README.md                   # Complete implementation report and documentation
```

---

## 🎯 Milestone Requirements Mapping

### 🌟 Milestone 1: Core System & Defect Tracking
1. **Application Structure**: Modular architecture separating models, auth, issues, analytics, and APIs.
2. **User Authentication & RBAC**:
   - Secure password hashing using Werkzeug `generate_password_hash`.
   - Granular authorization checks for `Admin`, `Project Manager`, `Developer`, and `Tester`.
   - Unauthorized access properly rejected with flash alerts and status 403/redirects.
3. **Issue Management**:
   - Create issues with automatic project-prefixed keys (e.g., `BF-101`, `PAY-201`).
   - List, search, filter, edit, and delete issues.
   - Developer assignment with full tracking in the activity log.
4. **Dashboard & UI**:
   - Responsive Bootstrap 5 interface.
   - KPI counters: Total, Open, In-Progress, and Resolved.
   - Recent defect activity table and live activity feed.
5. **Database Management**:
   - SQLite relational schema (`bugflow.db`) with indexes and foreign-key integrity.
6. **Automated Testing**:
   - Tests for authentication, RBAC, issue CRUD, and dashboard calculations.

---

### 🚀 Milestone 2: Classification, Workflow & Collaboration
1. **Issue Classification Dropdowns**:
   - **Issue Type**: `Bug`, `Feature`, `Task`, `Improvement`.
   - **Severity**: `Critical`, `High`, `Medium`, `Low`.
   - **Priority**: `Urgent`, `High`, `Medium`, `Low`.
   - **Affected Module**: `Auth`, `UI`, `Backend`, `Database`, `API`, `Payment`, `Reporting`, `Notification`, `General`.
   - All fields persisted in SQLite and displayed across list and detail pages.
2. **Defect Lifecycle & State Machine**:
   - Strictly enforced status transitions:
     - `Open` &rarr; `In Progress`
     - `In Progress` &rarr; `Ready for Testing` or `Open`
     - `Ready for Testing` &rarr; `Resolved` (by QA) or `In Progress` (Bug rejected)
     - `Resolved` &rarr; `Closed` (by PM/Admin) or `In Progress` (Reopened)
     - `Closed` &rarr; `Open` (Reopened)
   - **Invalid transitions are rejected**: For example, moving directly from `Open` to `Closed` is blocked with an explicit error message.
   - Visual Workflow Stepper on the issue details page reflecting progress.
3. **Comments & Collaboration**:
   - Timestamped comment threads with author badges and role identification.
4. **File Attachments**:
   - Secure upload handling (`UUID` filenames), size limits (16MB), and download endpoints.
5. **Sprint Management**:
   - Create sprints with goals, start/end dates, and status (`Planned`, `Active`, `Completed`).
   - Assign issues to sprints with visual progress calculation.
6. **Activity History / Audit Trail**:
   - Automatic chronological logging of every status transition, assignment, comment, attachment, and commit link.

---

### 🤖 Milestone 3: AI Assistant, GitHub Integration & CI/CD
1. **Embedded AI Defect Intelligence Assistant (`ai_assistant.py`)**:
   - **Auto-Triage**: Analyzes defect title and reproduction steps to automatically predict Module, Severity, Priority, and Issue Type.
   - **Duplicate Detection**: Uses **TF-IDF Vectorization** and **Cosine Similarity** (`scikit-learn`) across the project repository to identify duplicate or related bugs with similarity percentages.
   - **Automated Root Cause Diagnosis (RCA)**: Pattern-matches stack traces and exceptions (`NullPointerException`, `IntegrityError`, `CORS`, `401 Unauthorized`, `Timeout`) to provide likely causes and recommended code fixes.
   - **QA Test Case Generator**: Synthesizes Positive, Boundary, and Regression test verification procedures.
2. **GitHub Integration**:
   - Link commits to issues via SHA, commit message, branch, and author.
   - Dedicated Webhook endpoint: `POST /api/github/webhook`.
   - Automatically parses commit messages for keywords (e.g. `fixes #BF-101`, `closes #BF-102`), links the commit, logs activity, and advances status to `Ready for Testing`.
3. **Comprehensive REST API**:
   - `GET /api/issues` &mdash; List issues with multi-filters.
   - `POST /api/issues` &mdash; Create issue via JSON.
   - `GET /api/issues/<id>` &mdash; Complete issue details with comments, attachments, commits.
   - `PATCH /api/issues/<id>/status` &mdash; Validated status transition.
   - `POST /api/issues/<id>/comments` &mdash; Post comment.
   - `GET /api/projects` & `POST /api/projects` &mdash; Manage projects.
   - `GET /api/sprints` &mdash; List sprints.
   - `POST /api/ai/analyze` &mdash; Autonomous defect triage.
   - `POST /api/github/webhook` &mdash; GitHub push webhook handler.
4. **Project Analytics & Charts**:
   - Interactive Chart.js charts: Status distribution doughnut, Severity breakdown bar, Affected Module polar chart, Priority distribution, and Developer workload table.
5. **CI/CD GitHub Actions Pipeline**:
   - `.github/workflows/ci.yml` running automated pytest suite across Python 3.11 and 3.12.

---

## 🧪 Demonstration Guide: End-to-End Defect Lifecycle

Follow these steps to demonstrate the complete workflow during internship evaluation:

1. **Step 1 &mdash; Login as Tester**:
   - Go to `/login`, click the **Tester: qa_emily** button, and sign in.
2. **Step 2 &mdash; Report a Defect with AI Assistance**:
   - Click **Report Defect**.
   - Enter Title: `NullPointerException in TokenAuthFilter when JWT signature expires`.
   - Click **🪄 AI Auto-Fill & Triage**.
   - Notice the AI immediately classifies Module as `Auth`, Severity as `Critical`, Priority as `Urgent`, and diagnoses the Root Cause!
   - Click **Submit Defect**. The issue `BF-101` is created in status `Open`.
3. **Step 3 &mdash; Switch to Project Manager**:
   - Use the top bar to switch to **Project Manager (Sarah)**.
   - On the issue page, assign the issue to Developer **Alex Rivera** and allocate it to **Sprint 1**.
   - Check the **Activity History** &mdash; both actions are chronologically recorded.
4. **Step 4 &mdash; Switch to Developer**:
   - Switch to **Developer (Alex)**.
   - Click **Move to In Progress**.
   - Post a comment: *"Investigating TokenAuthFilter; adding try-catch for ExpiredSignatureError."*
   - Click **Link Commit**: Enter hash `a7f439c` and message `fixes #BF-101: handle expired jwt`.
   - Click **Ready for QA Testing**. Status changes to `Ready for Testing`.
5. **Step 5 &mdash; Switch to Tester for Verification**:
   - Switch to **Tester (Emily)**.
   - Upload a test verification screenshot or log file (`.log` or `.png`).
   - Click **Verify & Resolve Defect**. Status changes to `Resolved`.
6. **Step 6 &mdash; Switch to PM / Admin for Closure**:
   - Switch to **PM** or **Admin**.
   - Click **Close Defect**. Defect is officially `Closed`.
7. **Step 7 &mdash; View Analytics & Audit Log**:
   - Navigate to **Analytics** to see the updated charts and developer workload metrics.
   - Navigate to **Management &rarr; Global Audit Log** to inspect the complete audit trail.

---

## 🛠️ Verification & Test Results

Run all 11 automated test suites:
```bash
pytest tests/test_bugflow.py -v
```

Output:
```
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_01_user_authentication_success_and_failure PASSED [  9%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_02_role_based_access_control PASSED [ 18%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_03_issue_creation_and_assignment PASSED [ 27%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_04_dashboard_metrics PASSED [ 36%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_05_milestone2_issue_classification_dropdowns PASSED [ 45%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_06_valid_and_invalid_status_transitions_workflow PASSED [ 54%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_07_comments_collaboration PASSED [ 63%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_08_attachments_upload_and_download PASSED [ 72%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_09_rest_api_crud_and_status PASSED [ 81%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_10_ai_intelligent_assistant PASSED [ 90%]
tests/test_bugflow.py::BugFlowComprehensiveTestSuite::test_11_github_webhook_and_commit_synchronization PASSED [100%]

====================== 11 passed in 29.96s ======================
```

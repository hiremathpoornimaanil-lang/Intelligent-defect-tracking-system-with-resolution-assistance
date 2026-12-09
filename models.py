from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# Roles definition
class Role:
    ADMIN = 'Admin'
    PROJECT_MANAGER = 'Project Manager'
    DEVELOPER = 'Developer'
    TESTER = 'Tester'
    
    ALL = [ADMIN, PROJECT_MANAGER, DEVELOPER, TESTER]

# Valid Issue Statuses & Allowed Transitions
class IssueStatus:
    OPEN = 'Open'
    IN_PROGRESS = 'In Progress'
    READY_FOR_TESTING = 'Ready for Testing'
    RESOLVED = 'Resolved'
    CLOSED = 'Closed'
    
    ALL = [OPEN, IN_PROGRESS, READY_FOR_TESTING, RESOLVED, CLOSED]
    
    # Allowed transitions: current_status -> list of allowed next statuses
    VALID_TRANSITIONS = {
        OPEN: [IN_PROGRESS],
        IN_PROGRESS: [READY_FOR_TESTING, OPEN],
        READY_FOR_TESTING: [RESOLVED, IN_PROGRESS],
        RESOLVED: [CLOSED, IN_PROGRESS],
        CLOSED: [OPEN]  # Re-opened
    }
    
    @classmethod
    def is_valid_transition(cls, current_status, new_status):
        if current_status == new_status:
            return True
        allowed = cls.VALID_TRANSITIONS.get(current_status, [])
        return new_status in allowed


class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(30), nullable=False, default=Role.DEVELOPER)
    full_name = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    reported_issues = db.relationship('Issue', foreign_keys='Issue.reporter_id', backref='reporter', lazy='dynamic')
    assigned_issues = db.relationship('Issue', foreign_keys='Issue.assignee_id', backref='assignee', lazy='dynamic')
    comments = db.relationship('Comment', backref='author', lazy='dynamic')
    activity_logs = db.relationship('ActivityLog', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def can_assign_issues(self):
        return self.role in [Role.ADMIN, Role.PROJECT_MANAGER]
        
    def can_delete_issues(self):
        return self.role in [Role.ADMIN, Role.PROJECT_MANAGER]
        
    def can_close_issues(self):
        return self.role in [Role.ADMIN, Role.PROJECT_MANAGER]
        
    def can_verify_issues(self):
        return self.role in [Role.ADMIN, Role.PROJECT_MANAGER, Role.TESTER]
        
    def can_develop_issues(self):
        return self.role in [Role.ADMIN, Role.PROJECT_MANAGER, Role.DEVELOPER]

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'full_name': self.full_name,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Project(db.Model):
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    key = db.Column(db.String(10), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    issues = db.relationship('Issue', backref='project', lazy='dynamic', cascade='all, delete-orphan')
    sprints = db.relationship('Sprint', backref='project', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'key': self.key,
            'description': self.description,
            'total_issues': self.issues.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Sprint(db.Model):
    __tablename__ = 'sprints'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    goal = db.Column(db.Text, nullable=True)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='Active')  # Planned, Active, Completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    issues = db.relationship('Issue', backref='sprint', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'name': self.name,
            'goal': self.goal,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'status': self.status,
            'issue_count': self.issues.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Issue(db.Model):
    __tablename__ = 'issues'
    
    id = db.Column(db.Integer, primary_key=True)
    issue_key = db.Column(db.String(20), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    
    # Milestone 2 additions: Issue Type, Severity, Priority, Affected Module
    issue_type = db.Column(db.String(50), default='Bug')         # Bug, Feature, Task, Improvement
    severity = db.Column(db.String(50), default='Medium')        # Low, Medium, High, Critical
    priority = db.Column(db.String(50), default='Medium')        # Low, Medium, High, Urgent
    status = db.Column(db.String(50), default=IssueStatus.OPEN)  # Open, In Progress, Ready for Testing, Resolved, Closed
    affected_module = db.Column(db.String(100), default='General') # Auth, UI, Backend, API, Database, Payment, Notification, Reporting
    
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    sprint_id = db.Column(db.Integer, db.ForeignKey('sprints.id'), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    comments = db.relationship('Comment', backref='issue', lazy='dynamic', cascade='all, delete-orphan')
    attachments = db.relationship('Attachment', backref='issue', lazy='dynamic', cascade='all, delete-orphan')
    activity_logs = db.relationship('ActivityLog', backref='issue', lazy='dynamic', cascade='all, delete-orphan')
    github_commits = db.relationship('GitHubCommit', backref='issue', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'issue_key': self.issue_key,
            'title': self.title,
            'description': self.description,
            'issue_type': self.issue_type,
            'severity': self.severity,
            'priority': self.priority,
            'status': self.status,
            'affected_module': self.affected_module,
            'project_id': self.project_id,
            'project_name': self.project.name if self.project else None,
            'project_key': self.project.key if self.project else None,
            'reporter': self.reporter.full_name if self.reporter else None,
            'reporter_id': self.reporter_id,
            'assignee': self.assignee.full_name if self.assignee else 'Unassigned',
            'assignee_id': self.assignee_id,
            'sprint_id': self.sprint_id,
            'sprint_name': self.sprint.name if self.sprint else None,
            'comments_count': self.comments.count(),
            'attachments_count': self.attachments.count(),
            'commits_count': self.github_commits.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class Comment(db.Model):
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'issue_id': self.issue_id,
            'user_id': self.user_id,
            'author_name': self.author.full_name if self.author else 'Unknown',
            'author_role': self.author.role if self.author else '',
            'content': self.content,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class Attachment(db.Model):
    __tablename__ = 'attachments'
    
    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer, default=0)
    file_type = db.Column(db.String(100), default='application/octet-stream')
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    uploader = db.relationship('User', backref='attachments')

    def to_dict(self):
        return {
            'id': self.id,
            'issue_id': self.issue_id,
            'filename': self.filename,
            'stored_filename': self.stored_filename,
            'file_size': self.file_size,
            'file_type': self.file_type,
            'uploaded_by': self.uploader.full_name if self.uploader else 'Unknown',
            'uploaded_at': self.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    field_name = db.Column(db.String(100), nullable=True)
    old_value = db.Column(db.Text, nullable=True)
    new_value = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'issue_id': self.issue_id,
            'user_name': self.user.full_name if self.user else 'System',
            'user_role': self.user.role if self.user else 'System',
            'action': self.action,
            'field_name': self.field_name,
            'old_value': self.old_value,
            'new_value': self.new_value,
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }


class GitHubCommit(db.Model):
    __tablename__ = 'github_commits'
    
    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False)
    commit_hash = db.Column(db.String(64), nullable=False)
    commit_message = db.Column(db.Text, nullable=False)
    author_name = db.Column(db.String(100), default='Developer')
    commit_url = db.Column(db.String(255), nullable=True)
    branch = db.Column(db.String(100), default='main')
    linked_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'issue_id': self.issue_id,
            'commit_hash': self.commit_hash,
            'short_hash': self.commit_hash[:7] if self.commit_hash else '',
            'commit_message': self.commit_message,
            'author_name': self.author_name,
            'commit_url': self.commit_url,
            'branch': self.branch,
            'linked_at': self.linked_at.strftime('%Y-%m-%d %H:%M:%S')
        }

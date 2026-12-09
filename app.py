import os
from flask import Flask, render_template, redirect, url_for, session
from config import Config
from models import db, User, Project, Issue, Sprint, ActivityLog, Role, IssueStatus
from auth import auth_bp, get_current_user, login_required
from issues import issues_bp
from sprints import sprints_bp
from api import api_bp
from analytics import analytics_bp

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(issues_bp)
    app.register_blueprint(sprints_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(analytics_bp)

    # Context processors for all Jinja templates
    @app.context_processor
    def inject_globals():
        user = get_current_user()
        total_open = Issue.query.filter(Issue.status.in_([IssueStatus.OPEN, IssueStatus.IN_PROGRESS])).count() if user else 0
        return {
            'current_user': user,
            'Role': Role,
            'IssueStatus': IssueStatus,
            'total_open_issues': total_open
        }

    # Root route
    @app.route('/')
    def index():
        if 'user_id' in session:
            return redirect(url_for('dashboard'))
        return redirect(url_for('auth.login'))

    # Milestone 1 Dashboard
    @app.route('/dashboard')
    @login_required
    def dashboard():
        user = get_current_user()
        
        # Summary counts
        total_issues = Issue.query.count()
        open_issues = Issue.query.filter_by(status=IssueStatus.OPEN).count()
        in_progress_issues = Issue.query.filter_by(status=IssueStatus.IN_PROGRESS).count()
        testing_issues = Issue.query.filter_by(status=IssueStatus.READY_FOR_TESTING).count()
        resolved_issues = Issue.query.filter(Issue.status.in_([IssueStatus.RESOLVED, IssueStatus.CLOSED])).count()
        
        # Issues assigned to current user
        my_issues = Issue.query.filter_by(assignee_id=user.id).order_by(Issue.created_at.desc()).limit(5).all()
        
        # Recent activity & issues
        recent_issues = Issue.query.order_by(Issue.created_at.desc()).limit(10).all()
        recent_logs = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(8).all()
        
        # Active projects & sprints
        projects = Project.query.all()
        active_sprints = Sprint.query.filter_by(status='Active').all()

        return render_template(
            'dashboard.html',
            total_issues=total_issues,
            open_issues=open_issues,
            in_progress_issues=in_progress_issues,
            testing_issues=testing_issues,
            resolved_issues=resolved_issues,
            recent_issues=recent_issues,
            recent_logs=recent_logs,
            my_issues=my_issues,
            projects=projects,
            active_sprints=active_sprints
        )

    # CLI commands for easy setup
    @app.cli.command('init-db')
    def init_db():
        """Initialize database tables."""
        with app.app_context():
            db.create_all()
            print("Database initialized successfully.")

    return app

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True, host='127.0.0.1', port=5000)

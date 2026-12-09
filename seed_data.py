from datetime import datetime, date, timedelta
from app import create_app
from models import db, User, Project, Sprint, Issue, Comment, ActivityLog, GitHubCommit, Role, IssueStatus

def seed_database():
    app = create_app()
    with app.app_context():
        # Drop and re-create tables cleanly
        db.drop_all()
        db.create_all()
        
        print("🌱 Seeding Users...")
        # 1. Users
        admin = User(username='admin', email='admin@bugflow.io', full_name='System Administrator', role=Role.ADMIN)
        admin.set_password('password123')
        
        pm = User(username='pm_sarah', email='sarah.pm@bugflow.io', full_name='Sarah Jenkins', role=Role.PROJECT_MANAGER)
        pm.set_password('password123')
        
        dev1 = User(username='dev_alex', email='alex.dev@bugflow.io', full_name='Alex Rivera', role=Role.DEVELOPER)
        dev1.set_password('password123')
        
        dev2 = User(username='dev_john', email='john.dev@bugflow.io', full_name='John Doe', role=Role.DEVELOPER)
        dev2.set_password('password123')
        
        tester = User(username='qa_emily', email='emily.qa@bugflow.io', full_name='Emily Watson', role=Role.TESTER)
        tester.set_password('password123')
        
        db.session.add_all([admin, pm, dev1, dev2, tester])
        db.session.flush()

        print("🌱 Seeding Projects...")
        # 2. Projects
        p1 = Project(name='BugFlow Core Platform', key='BF', description='Intelligent defect tracking engine, workflow orchestrator, and ML assistant.')
        p2 = Project(name='FinTech Payment Gateway', key='PAY', description='Secure transaction processing, billing pipelines, and webhook handlers.')
        db.session.add_all([p1, p2])
        db.session.flush()

        print("🌱 Seeding Sprints...")
        # 3. Sprints
        sprint1 = Sprint(
            project_id=p1.id,
            name='Sprint 1 - Core Workflow & Triage',
            goal='Deliver end-to-end bug tracking, role-based status transitions, and AI auto-triage.',
            start_date=date.today() - timedelta(days=7),
            end_date=date.today() + timedelta(days=7),
            status='Active'
        )
        sprint2 = Sprint(
            project_id=p1.id,
            name='Sprint 2 - CI/CD & GitHub Sync',
            goal='Integrate GitHub commit webhooks and automated regression test workflows.',
            start_date=date.today() + timedelta(days=8),
            end_date=date.today() + timedelta(days=22),
            status='Planned'
        )
        db.session.add_all([sprint1, sprint2])
        db.session.flush()

        print("🌱 Seeding Issues...")
        # 4. Issues demonstrating the complete defect workflow
        i1 = Issue(
            issue_key='BF-101',
            title='NullPointerException in TokenAuthFilter when JWT signature expires',
            description='Users intermittently experience HTTP 500 error during background token refresh. Traceback reveals AttributeError: \'NoneType\' object has no attribute \'get_claims\'.',
            issue_type='Bug',
            severity='Critical',
            priority='Urgent',
            status=IssueStatus.IN_PROGRESS,
            affected_module='Auth',
            project_id=p1.id,
            reporter_id=tester.id,
            assignee_id=dev1.id,
            sprint_id=sprint1.id
        )

        i2 = Issue(
            issue_key='BF-102',
            title='Unique constraint violation during rapid concurrent project initialization',
            description='When two managers create projects with identical prefix in the same millisecond window, SQLite IntegrityError is thrown instead of a friendly validation message.',
            issue_type='Bug',
            severity='High',
            priority='High',
            status=IssueStatus.READY_FOR_TESTING,
            affected_module='Database',
            project_id=p1.id,
            reporter_id=pm.id,
            assignee_id=dev2.id,
            sprint_id=sprint1.id
        )

        i3 = Issue(
            issue_key='BF-103',
            title='Responsive navbar hamburger button fails to toggle on mobile viewports',
            description='On screen widths below 768px, tapping the hamburger icon throws a Bootstrap JS TypeError and modal drawer does not expand.',
            issue_type='Bug',
            severity='Medium',
            priority='Medium',
            status=IssueStatus.RESOLVED,
            affected_module='UI',
            project_id=p1.id,
            reporter_id=tester.id,
            assignee_id=dev1.id,
            sprint_id=sprint1.id
        )

        i4 = Issue(
            issue_key='BF-104',
            title='CORS preflight rejection on /api/issues endpoint from localhost:3000',
            description='Cross-origin request blocked: The Same Origin Policy disallows reading the remote resource at http://127.0.0.1:5000/api/issues due to missing Access-Control-Allow-Origin header.',
            issue_type='Bug',
            severity='High',
            priority='High',
            status=IssueStatus.OPEN,
            affected_module='API',
            project_id=p1.id,
            reporter_id=dev2.id,
            assignee_id=None,
            sprint_id=sprint1.id
        )

        i5 = Issue(
            issue_key='BF-105',
            title='Export bug audit history log into formatted CSV and PDF reports',
            description='Requirement to allow Project Managers and Auditors to download the complete chronological activity trail for compliance.',
            issue_type='Feature',
            severity='Low',
            priority='Low',
            status=IssueStatus.CLOSED,
            affected_module='Reporting',
            project_id=p1.id,
            reporter_id=pm.id,
            assignee_id=dev1.id,
            sprint_id=sprint1.id
        )

        i6 = Issue(
            issue_key='PAY-201',
            title='Stripe webhook gateway timeout 504 causes double-debit under heavy load',
            description='Under network spikes, the webhook handler takes > 5000ms, triggering automated retries and creating duplicate invoice receipts.',
            issue_type='Bug',
            severity='Critical',
            priority='Urgent',
            status=IssueStatus.OPEN,
            affected_module='Payment',
            project_id=p2.id,
            reporter_id=pm.id,
            assignee_id=dev2.id,
            sprint_id=None
        )

        db.session.add_all([i1, i2, i3, i4, i5, i6])
        db.session.flush()

        print("🌱 Seeding Activity Logs...")
        # 5. Activity Logs for Audit History
        logs = [
            ActivityLog(issue_id=i1.id, user_id=tester.id, action='Created', field_name='issue', old_value=None, new_value='Issue created with status Open'),
            ActivityLog(issue_id=i1.id, user_id=pm.id, action='Assigned', field_name='assignee', old_value='Unassigned', new_value='Alex Rivera'),
            ActivityLog(issue_id=i1.id, user_id=dev1.id, action='Status Changed', field_name='status', old_value=IssueStatus.OPEN, new_value=IssueStatus.IN_PROGRESS),
            
            ActivityLog(issue_id=i2.id, user_id=pm.id, action='Created', field_name='issue', old_value=None, new_value='Issue created with status Open'),
            ActivityLog(issue_id=i2.id, user_id=dev2.id, action='Status Changed', field_name='status', old_value=IssueStatus.OPEN, new_value=IssueStatus.IN_PROGRESS),
            ActivityLog(issue_id=i2.id, user_id=dev2.id, action='Status Changed', field_name='status', old_value=IssueStatus.IN_PROGRESS, new_value=IssueStatus.READY_FOR_TESTING),
            
            ActivityLog(issue_id=i3.id, user_id=tester.id, action='Created', field_name='issue', old_value=None, new_value='Issue created with status Open'),
            ActivityLog(issue_id=i3.id, user_id=dev1.id, action='Status Changed', field_name='status', old_value=IssueStatus.OPEN, new_value=IssueStatus.IN_PROGRESS),
            ActivityLog(issue_id=i3.id, user_id=dev1.id, action='Status Changed', field_name='status', old_value=IssueStatus.IN_PROGRESS, new_value=IssueStatus.READY_FOR_TESTING),
            ActivityLog(issue_id=i3.id, user_id=tester.id, action='Status Changed', field_name='status', old_value=IssueStatus.READY_FOR_TESTING, new_value=IssueStatus.RESOLVED),
            
            ActivityLog(issue_id=i5.id, user_id=pm.id, action='Status Changed', field_name='status', old_value=IssueStatus.RESOLVED, new_value=IssueStatus.CLOSED)
        ]
        db.session.add_all(logs)

        print("🌱 Seeding Comments...")
        # 6. Comments demonstrating collaboration
        comments = [
            Comment(issue_id=i1.id, user_id=tester.id, content='Reproduced consistently on Chrome v126 and Firefox v127 when session cookie exceeds 15 minutes.'),
            Comment(issue_id=i1.id, user_id=dev1.id, content='Identified the issue in TokenAuthFilter: we need to handle ExpiredSignatureError with a clean redirect rather than letting it throw unhandled.'),
            Comment(issue_id=i2.id, user_id=dev2.id, content='Added database-level advisory lock and form validation check before transaction commit.'),
            Comment(issue_id=i3.id, user_id=tester.id, content='Verified fix across iPhone 14 Safari, Pixel 7 Chrome, and desktop breakpoint simulations. Passes all criteria!')
        ]
        db.session.add_all(comments)

        print("🌱 Seeding GitHub Commits...")
        # 7. GitHub Commits linked to issues (Milestone 3 requirement)
        commits = [
            GitHubCommit(
                issue_id=i1.id,
                commit_hash='a7f439c2d1b8e90a5f782341c9b84e031df72a15',
                commit_message='fix(auth): catch ExpiredSignatureError and return 401 JSON refs #BF-101',
                author_name='Alex Rivera',
                branch='feature/auth-jwt-fix',
                commit_url='https://github.com/organization/bugflow/commit/a7f439c2d1b8e90a5f782341c9b84e031df72a15'
            ),
            GitHubCommit(
                issue_id=i2.id,
                commit_hash='3e89bc514f27d8102a9b3c4d5e6f7a8b9c0d1e2f',
                commit_message='fixes #BF-102: add pre-check validation and retry lock for project key creation',
                author_name='John Doe',
                branch='main',
                commit_url='https://github.com/organization/bugflow/commit/3e89bc514f27d8102a9b3c4d5e6f7a8b9c0d1e2f'
            ),
            GitHubCommit(
                issue_id=i3.id,
                commit_hash='9c0d1e2f3e89bc514f27d8102a9b3c4d5e6f7a8b',
                commit_message='fixes #BF-103: fix bootstrap navbar toggle z-index and event listener registration',
                author_name='Alex Rivera',
                branch='main',
                commit_url='https://github.com/organization/bugflow/commit/9c0d1e2f3e89bc514f27d8102a9b3c4d5e6f7a8b'
            )
        ]
        db.session.add_all(commits)

        db.session.commit()
        print("✅ BugFlow Database successfully seeded with demo users, projects, issues, comments, activity logs, and GitHub commits!")

if __name__ == '__main__':
    seed_database()

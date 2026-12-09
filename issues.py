import os
import uuid
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, send_from_directory, jsonify
from werkzeug.utils import secure_filename

from models import db, Issue, Project, User, Sprint, Comment, Attachment, ActivityLog, GitHubCommit, Role, IssueStatus
from auth import login_required, role_required, get_current_user
from ai_assistant import IntelligentAssistant

issues_bp = Blueprint('issues', __name__, url_prefix='/issues')

def allowed_file(filename):
    allowed_exts = current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'pdf', 'txt', 'zip'})
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_exts

@issues_bp.route('/')
@login_required
def list_issues():
    query = Issue.query
    
    # Search filter (keyword in title, description, or issue key)
    search = request.args.get('search', '').strip()
    if search:
        query = query.filter(
            (Issue.title.ilike(f'%{search}%')) |
            (Issue.description.ilike(f'%{search}%')) |
            (Issue.issue_key.ilike(f'%{search}%'))
        )
        
    # Filters
    status_filter = request.args.get('status')
    if status_filter and status_filter in IssueStatus.ALL:
        query = query.filter(Issue.status == status_filter)
        
    type_filter = request.args.get('type')
    if type_filter:
        query = query.filter(Issue.issue_type == type_filter)
        
    severity_filter = request.args.get('severity')
    if severity_filter:
        query = query.filter(Issue.severity == severity_filter)
        
    priority_filter = request.args.get('priority')
    if priority_filter:
        query = query.filter(Issue.priority == priority_filter)
        
    module_filter = request.args.get('module')
    if module_filter:
        query = query.filter(Issue.affected_module == module_filter)
        
    project_filter = request.args.get('project_id', type=int)
    if project_filter:
        query = query.filter(Issue.project_id == project_filter)
        
    sprint_filter = request.args.get('sprint_id', type=int)
    if sprint_filter:
        query = query.filter(Issue.sprint_id == sprint_filter)
        
    assignee_filter = request.args.get('assignee_id', type=int)
    if assignee_filter:
        query = query.filter(Issue.assignee_id == assignee_filter)
        
    # Order by updated_at or created_at descending
    issues = query.order_by(Issue.created_at.desc()).all()
    
    projects = Project.query.order_by(Project.name).all()
    users = User.query.order_by(User.full_name).all()
    developers = User.query.filter_by(role=Role.DEVELOPER).all()
    sprints = Sprint.query.filter_by(status='Active').all()
    
    modules = ['Auth', 'UI', 'Backend', 'Database', 'API', 'Payment', 'Reporting', 'Notification', 'General']
    
    return render_template(
        'issues/list.html',
        issues=issues,
        projects=projects,
        users=users,
        developers=developers,
        sprints=sprints,
        modules=modules,
        current_filters=request.args
    )


@issues_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create_issue():
    user = get_current_user()
    projects = Project.query.order_by(Project.name).all()
    developers = User.query.order_by(User.full_name).all()
    sprints = Sprint.query.all()
    modules = ['Auth', 'UI', 'Backend', 'Database', 'API', 'Payment', 'Reporting', 'Notification', 'General']
    
    if not projects:
        flash('Please create a project first before reporting an issue.', 'warning')
        return redirect(url_for('admin_projects'))
        
    if request.method == 'POST':
        project_id = request.form.get('project_id', type=int)
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        issue_type = request.form.get('issue_type', 'Bug')
        severity = request.form.get('severity', 'Medium')
        priority = request.form.get('priority', 'Medium')
        affected_module = request.form.get('affected_module', 'General')
        assignee_id = request.form.get('assignee_id', type=int)
        sprint_id = request.form.get('sprint_id', type=int)
        
        if not title or not description or not project_id:
            flash('Project, Title, and Description are required fields.', 'danger')
            return render_template('issues/create.html', projects=projects, developers=developers, sprints=sprints, modules=modules)
            
        project = Project.query.get(project_id)
        if not project:
            flash('Invalid project selected.', 'danger')
            return redirect(url_for('issues.create_issue'))
            
        # Generate issue key like BF-101
        last_issue = Issue.query.filter_by(project_id=project_id).order_by(Issue.id.desc()).first()
        next_number = (last_issue.id + 100) if last_issue else 101
        issue_key = f"{project.key}-{next_number}"
        
        issue = Issue(
            issue_key=issue_key,
            title=title,
            description=description,
            issue_type=issue_type,
            severity=severity,
            priority=priority,
            status=IssueStatus.OPEN,
            affected_module=affected_module,
            project_id=project_id,
            reporter_id=user.id,
            assignee_id=assignee_id if assignee_id else None,
            sprint_id=sprint_id if sprint_id else None
        )
        db.session.add(issue)
        db.session.flush() # Populate issue.id
        
        # Log activity
        log = ActivityLog(
            issue_id=issue.id,
            user_id=user.id,
            action='Created',
            field_name='issue',
            old_value=None,
            new_value=f'Issue {issue.issue_key} created with initial status Open'
        )
        db.session.add(log)
        
        if assignee_id:
            assignee_user = User.query.get(assignee_id)
            assign_log = ActivityLog(
                issue_id=issue.id,
                user_id=user.id,
                action='Assigned',
                field_name='assignee',
                old_value='Unassigned',
                new_value=assignee_user.full_name if assignee_user else 'Unknown'
            )
            db.session.add(assign_log)
            
        db.session.commit()
        flash(f'Issue {issue.issue_key} created successfully!', 'success')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    return render_template('issues/create.html', projects=projects, developers=developers, sprints=sprints, modules=modules)


@issues_bp.route('/<int:issue_id>')
@login_required
def issue_detail(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    
    # Available next statuses for current state
    allowed_next_statuses = IssueStatus.VALID_TRANSITIONS.get(issue.status, [])
    
    # Comments, attachments, activity history, and github commits
    comments = issue.comments.order_by(Comment.created_at.asc()).all()
    attachments = issue.attachments.order_by(Attachment.uploaded_at.desc()).all()
    activity_logs = issue.activity_logs.order_by(ActivityLog.timestamp.desc()).all()
    github_commits = issue.github_commits.order_by(GitHubCommit.linked_at.desc()).all()
    
    developers = User.query.order_by(User.full_name).all()
    sprints = Sprint.query.filter_by(project_id=issue.project_id).all()
    
    # Intelligent Assistant insights
    ai_analysis = IntelligentAssistant.analyze_issue(issue.title, issue.description)
    similar_issues = IntelligentAssistant.find_duplicate_issues(issue.title, issue.description, issue.project_id, issue.id)
    
    return render_template(
        'issues/detail.html',
        issue=issue,
        current_user=user,
        allowed_next_statuses=allowed_next_statuses,
        comments=comments,
        attachments=attachments,
        activity_logs=activity_logs,
        github_commits=github_commits,
        developers=developers,
        sprints=sprints,
        ai_analysis=ai_analysis,
        similar_issues=similar_issues
    )


@issues_bp.route('/<int:issue_id>/status', methods=['POST'])
@login_required
def update_status(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    new_status = request.form.get('status')
    comment_text = request.form.get('comment', '').strip()
    
    if not new_status or new_status not in IssueStatus.ALL:
        flash(f'Invalid status specified: {new_status}', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    # Validate Status Transition State Machine (Milestone 2 Requirement)
    if not IssueStatus.is_valid_transition(issue.status, new_status):
        flash(f'Invalid status transition rejected: Cannot transition directly from "{issue.status}" to "{new_status}". Allowed transitions: {", ".join(IssueStatus.VALID_TRANSITIONS.get(issue.status, ["None"]))}.', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    # Validate Role-Based Transition Permissions
    if new_status == IssueStatus.RESOLVED and not user.can_verify_issues():
        flash('Permission Denied: Only Testers, Project Managers, and Admins can verify and resolve issues.', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    if new_status == IssueStatus.CLOSED and not user.can_close_issues():
        flash('Permission Denied: Only Project Managers and Admins can officially close an issue.', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    if new_status in [IssueStatus.IN_PROGRESS, IssueStatus.READY_FOR_TESTING] and not user.can_develop_issues():
        flash('Permission Denied: Only Developers, Project Managers, and Admins can move issues through development stages.', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))

    old_status = issue.status
    issue.status = new_status
    issue.updated_at = datetime.utcnow()
    
    # Record Activity History
    log = ActivityLog(
        issue_id=issue.id,
        user_id=user.id,
        action='Status Changed',
        field_name='status',
        old_value=old_status,
        new_value=new_status
    )
    db.session.add(log)
    
    if comment_text:
        comm = Comment(
            issue_id=issue.id,
            user_id=user.id,
            content=f"[Status updated to {new_status}] {comment_text}"
        )
        db.session.add(comm)
        
    db.session.commit()
    flash(f'Status successfully transitioned from "{old_status}" to "{new_status}".', 'success')
    return redirect(url_for('issues.issue_detail', issue_id=issue.id))


@issues_bp.route('/<int:issue_id>/assign', methods=['POST'])
@login_required
def assign_issue(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    
    if not user.can_assign_issues():
        flash('Permission Denied: Only Project Managers and Admins can assign issues.', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    assignee_id = request.form.get('assignee_id', type=int)
    old_assignee_name = issue.assignee.full_name if issue.assignee else 'Unassigned'
    
    if assignee_id:
        target_user = User.query.get(assignee_id)
        if not target_user:
            flash('Invalid user selected.', 'danger')
            return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        issue.assignee_id = target_user.id
        new_assignee_name = target_user.full_name
    else:
        issue.assignee_id = None
        new_assignee_name = 'Unassigned'
        
    issue.updated_at = datetime.utcnow()
    
    log = ActivityLog(
        issue_id=issue.id,
        user_id=user.id,
        action='Assigned',
        field_name='assignee',
        old_value=old_assignee_name,
        new_value=new_assignee_name
    )
    db.session.add(log)
    db.session.commit()
    
    flash(f'Issue assigned to {new_assignee_name}.', 'success')
    return redirect(url_for('issues.issue_detail', issue_id=issue.id))


@issues_bp.route('/<int:issue_id>/sprint', methods=['POST'])
@login_required
def assign_sprint(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    sprint_id = request.form.get('sprint_id', type=int)
    
    old_sprint_name = issue.sprint.name if issue.sprint else 'No Sprint'
    
    if sprint_id:
        sprint = Sprint.query.get(sprint_id)
        if not sprint:
            flash('Invalid sprint selected.', 'danger')
            return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        issue.sprint_id = sprint.id
        new_sprint_name = sprint.name
    else:
        issue.sprint_id = None
        new_sprint_name = 'Backlog (No Sprint)'
        
    issue.updated_at = datetime.utcnow()
    
    log = ActivityLog(
        issue_id=issue.id,
        user_id=user.id,
        action='Sprint Assigned',
        field_name='sprint',
        old_value=old_sprint_name,
        new_value=new_sprint_name
    )
    db.session.add(log)
    db.session.commit()
    
    flash(f'Issue assigned to sprint: {new_sprint_name}.', 'success')
    return redirect(url_for('issues.issue_detail', issue_id=issue.id))


@issues_bp.route('/<int:issue_id>/comments', methods=['POST'])
@login_required
def add_comment(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    content = request.form.get('content', '').strip()
    
    if not content:
        flash('Comment cannot be empty.', 'warning')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    comment = Comment(
        issue_id=issue.id,
        user_id=user.id,
        content=content
    )
    db.session.add(comment)
    
    log = ActivityLog(
        issue_id=issue.id,
        user_id=user.id,
        action='Comment Added',
        field_name='comment',
        old_value=None,
        new_value=f'Comment by {user.full_name}'
    )
    db.session.add(log)
    db.session.commit()
    
    flash('Comment posted successfully.', 'success')
    return redirect(url_for('issues.issue_detail', issue_id=issue.id))


@issues_bp.route('/<int:issue_id>/attachments', methods=['POST'])
@login_required
def upload_attachment(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    
    if 'file' not in request.files:
        flash('No file selected.', 'warning')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    file = request.files['file']
    if file.filename == '':
        flash('No file selected.', 'warning')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    if file and allowed_file(file.filename):
        original_filename = secure_filename(file.filename)
        ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'dat'
        stored_filename = f"{uuid.uuid4().hex}.{ext}"
        
        upload_folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        file_path = os.path.join(upload_folder, stored_filename)
        file.save(file_path)
        file_size = os.path.getsize(file_path)
        
        attachment = Attachment(
            issue_id=issue.id,
            user_id=user.id,
            filename=original_filename,
            stored_filename=stored_filename,
            file_size=file_size,
            file_type=file.content_type or 'application/octet-stream'
        )
        db.session.add(attachment)
        
        log = ActivityLog(
            issue_id=issue.id,
            user_id=user.id,
            action='Attachment Added',
            field_name='attachment',
            old_value=None,
            new_value=f'Uploaded {original_filename} ({file_size // 1024} KB)'
        )
        db.session.add(log)
        db.session.commit()
        flash(f'File "{original_filename}" uploaded successfully.', 'success')
    else:
        flash('File type not allowed. Allowed types: PNG, JPG, PDF, TXT, LOG, JSON, CSV, ZIP', 'danger')
        
    return redirect(url_for('issues.issue_detail', issue_id=issue.id))


@issues_bp.route('/attachments/<int:attachment_id>/download')
@login_required
def download_attachment(attachment_id):
    att = Attachment.query.get_or_404(attachment_id)
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(
        upload_folder,
        att.stored_filename,
        download_name=att.filename,
        as_attachment=True
    )


@issues_bp.route('/<int:issue_id>/github-commit', methods=['POST'])
@login_required
def link_github_commit(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    
    commit_hash = request.form.get('commit_hash', '').strip()
    commit_message = request.form.get('commit_message', '').strip()
    author_name = request.form.get('author_name', user.full_name).strip()
    branch = request.form.get('branch', 'main').strip()
    commit_url = request.form.get('commit_url', '').strip()
    
    if not commit_hash or not commit_message:
        flash('Commit hash and message are required.', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    commit = GitHubCommit(
        issue_id=issue.id,
        commit_hash=commit_hash,
        commit_message=commit_message,
        author_name=author_name,
        branch=branch,
        commit_url=commit_url if commit_url else f"https://github.com/project/bugflow/commit/{commit_hash}"
    )
    db.session.add(commit)
    
    log = ActivityLog(
        issue_id=issue.id,
        user_id=user.id,
        action='GitHub Commit Linked',
        field_name='github_commit',
        old_value=None,
        new_value=f'Linked commit [{commit_hash[:7]}] "{commit_message[:60]}"'
    )
    db.session.add(log)
    
    # Intelligent GitHub Workflow sync: If commit message indicates a fix, auto-progress status
    lower_msg = commit_message.lower()
    if any(k in lower_msg for k in ['fix', 'fixes', 'fixed', 'resolved', 'resolve', 'closes', 'close']):
        if issue.status == IssueStatus.OPEN and IssueStatus.is_valid_transition(issue.status, IssueStatus.IN_PROGRESS):
            issue.status = IssueStatus.IN_PROGRESS
        if issue.status == IssueStatus.IN_PROGRESS and IssueStatus.is_valid_transition(issue.status, IssueStatus.READY_FOR_TESTING):
            issue.status = IssueStatus.READY_FOR_TESTING
            auto_log = ActivityLog(
                issue_id=issue.id,
                user_id=user.id,
                action='Status Changed',
                field_name='status',
                old_value=IssueStatus.IN_PROGRESS,
                new_value=IssueStatus.READY_FOR_TESTING
            )
            db.session.add(auto_log)
            flash(f'Commit linked and issue automatically moved to "Ready for Testing" via GitHub reference.', 'info')
            
    db.session.commit()
    flash(f'GitHub commit [{commit_hash[:7]}] linked to issue {issue.issue_key}.', 'success')
    return redirect(url_for('issues.issue_detail', issue_id=issue.id))


@issues_bp.route('/<int:issue_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_issue(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    projects = Project.query.all()
    developers = User.query.all()
    sprints = Sprint.query.filter_by(project_id=issue.project_id).all()
    modules = ['Auth', 'UI', 'Backend', 'Database', 'API', 'Payment', 'Reporting', 'Notification', 'General']
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        issue_type = request.form.get('issue_type', issue.issue_type)
        severity = request.form.get('severity', issue.severity)
        priority = request.form.get('priority', issue.priority)
        affected_module = request.form.get('affected_module', issue.affected_module)
        
        changes = []
        if title != issue.title:
            changes.append(('title', issue.title, title))
            issue.title = title
        if description != issue.description:
            changes.append(('description', 'Updated description', 'Updated description'))
            issue.description = description
        if issue_type != issue.issue_type:
            changes.append(('issue_type', issue.issue_type, issue_type))
            issue.issue_type = issue_type
        if severity != issue.severity:
            changes.append(('severity', issue.severity, severity))
            issue.severity = severity
        if priority != issue.priority:
            changes.append(('priority', issue.priority, priority))
            issue.priority = priority
        if affected_module != issue.affected_module:
            changes.append(('affected_module', issue.affected_module, affected_module))
            issue.affected_module = affected_module
            
        for field, old_val, new_val in changes:
            log = ActivityLog(
                issue_id=issue.id,
                user_id=user.id,
                action='Updated',
                field_name=field,
                old_value=str(old_val),
                new_value=str(new_val)
            )
            db.session.add(log)
            
        issue.updated_at = datetime.utcnow()
        db.session.commit()
        flash(f'Issue {issue.issue_key} updated successfully.', 'success')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    return render_template('issues/edit.html', issue=issue, projects=projects, developers=developers, sprints=sprints, modules=modules)


@issues_bp.route('/<int:issue_id>/delete', methods=['POST'])
@login_required
def delete_issue(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    user = get_current_user()
    
    if not user.can_delete_issues():
        flash('Permission Denied: Only Admins and Project Managers can delete issues.', 'danger')
        return redirect(url_for('issues.issue_detail', issue_id=issue.id))
        
    issue_key = issue.issue_key
    db.session.delete(issue)
    db.session.commit()
    flash(f'Issue {issue_key} was deleted successfully.', 'info')
    return redirect(url_for('issues.list_issues'))

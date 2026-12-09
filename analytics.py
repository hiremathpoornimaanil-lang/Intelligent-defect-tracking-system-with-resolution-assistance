from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models import db, Issue, Project, User, Sprint, ActivityLog, GitHubCommit, Role, IssueStatus
from auth import login_required, role_required, get_current_user

analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/analytics')
@login_required
def project_analytics():
    projects = Project.query.order_by(Project.name).all()
    selected_project_id = request.args.get('project_id', type=int)
    
    issue_query = Issue.query
    if selected_project_id:
        issue_query = issue_query.filter_by(project_id=selected_project_id)
        
    issues = issue_query.all()
    
    # 1. Status Breakdown
    status_counts = {s: 0 for s in IssueStatus.ALL}
    for i in issues:
        if i.status in status_counts:
            status_counts[i.status] += 1
            
    # 2. Severity Breakdown
    severity_counts = {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0}
    for i in issues:
        if i.severity in severity_counts:
            severity_counts[i.severity] += 1
            
    # 3. Priority Breakdown
    priority_counts = {'Urgent': 0, 'High': 0, 'Medium': 0, 'Low': 0}
    for i in issues:
        if i.priority in priority_counts:
            priority_counts[i.priority] += 1
            
    # 4. Module Breakdown
    module_counts = {}
    for i in issues:
        mod = i.affected_module or 'General'
        module_counts[mod] = module_counts.get(mod, 0) + 1
        
    # 5. Developer Workload
    devs = User.query.filter_by(role=Role.DEVELOPER).all()
    workload = []
    for d in devs:
        assigned = [i for i in issues if i.assignee_id == d.id]
        workload.append({
            'name': d.full_name,
            'total': len(assigned),
            'in_progress': sum(1 for i in assigned if i.status == IssueStatus.IN_PROGRESS),
            'resolved': sum(1 for i in assigned if i.status in [IssueStatus.RESOLVED, IssueStatus.CLOSED])
        })
        
    total_issues = len(issues)
    resolved_total = status_counts[IssueStatus.RESOLVED] + status_counts[IssueStatus.CLOSED]
    resolution_rate = round((resolved_total / total_issues * 100), 1) if total_issues > 0 else 0
    
    return render_template(
        'analytics/index.html',
        projects=projects,
        selected_project_id=selected_project_id,
        total_issues=total_issues,
        resolution_rate=resolution_rate,
        status_counts=status_counts,
        severity_counts=severity_counts,
        priority_counts=priority_counts,
        module_counts=module_counts,
        workload=workload
    )


# ----------------- ADMIN PORTAL -----------------
@analytics_bp.route('/admin/users')
@login_required
@role_required(Role.ADMIN)
def admin_users():
    users = User.query.order_by(User.id).all()
    roles = Role.ALL
    return render_template('admin/users.html', users=users, roles=roles)


@analytics_bp.route('/admin/users/create', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def admin_create_user():
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    full_name = request.form.get('full_name', '').strip()
    password = request.form.get('password', '')
    role = request.form.get('role', Role.DEVELOPER)
    
    if not username or not email or not password or not full_name:
        flash('All fields are required.', 'danger')
        return redirect(url_for('analytics.admin_users'))
        
    if User.query.filter((User.username == username) | (User.email == email)).first():
        flash('Username or email already exists.', 'danger')
        return redirect(url_for('analytics.admin_users'))
        
    user = User(
        username=username,
        email=email,
        full_name=full_name,
        role=role
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    
    flash(f'User "{full_name}" ({role}) created successfully.', 'success')
    return redirect(url_for('analytics.admin_users'))


@analytics_bp.route('/admin/users/<int:user_id>/role', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def admin_change_role(user_id):
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role')
    
    if new_role in Role.ALL:
        user.role = new_role
        db.session.commit()
        flash(f'Role for {user.full_name} updated to {new_role}.', 'success')
        
    return redirect(url_for('analytics.admin_users'))


@analytics_bp.route('/admin/projects', methods=['GET', 'POST'])
@login_required
@role_required(Role.ADMIN, Role.PROJECT_MANAGER)
def admin_projects():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        key = request.form.get('key', '').strip().upper()
        description = request.form.get('description', '').strip()
        
        if not name or not key:
            flash('Project Name and Key are required.', 'danger')
            return redirect(url_for('analytics.admin_projects'))
            
        if Project.query.filter_by(key=key).first():
            flash(f'Project key "{key}" is already in use.', 'danger')
            return redirect(url_for('analytics.admin_projects'))
            
        proj = Project(name=name, key=key, description=description)
        db.session.add(proj)
        db.session.commit()
        flash(f'Project "{name}" ({key}) created successfully.', 'success')
        return redirect(url_for('analytics.admin_projects'))
        
    projects = Project.query.all()
    return render_template('admin/projects.html', projects=projects)


@analytics_bp.route('/admin/audit-log')
@login_required
@role_required(Role.ADMIN, Role.PROJECT_MANAGER)
def admin_audit_log():
    page = request.args.get('page', 1, type=int)
    logs = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).paginate(page=page, per_page=25, error_out=False)
    return render_template('admin/audit_log.html', logs=logs)


# ----------------- AI COPILOT WORKBENCH -----------------
@analytics_bp.route('/ai-assistant')
@login_required
def ai_workbench():
    projects = Project.query.all()
    return render_template('ai/assistant.html', projects=projects)

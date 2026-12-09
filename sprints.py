from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Sprint, Project, Issue, Role
from auth import login_required, role_required, get_current_user

sprints_bp = Blueprint('sprints', __name__, url_prefix='/sprints')

@sprints_bp.route('/')
@login_required
def list_sprints():
    projects = Project.query.order_by(Project.name).all()
    project_id = request.args.get('project_id', type=int)
    
    query = Sprint.query
    if project_id:
        query = query.filter_by(project_id=project_id)
        
    sprints = query.order_by(Sprint.created_at.desc()).all()
    
    # Calculate progress for each sprint
    sprint_data = []
    for sp in sprints:
        total = sp.issues.count()
        closed_or_resolved = sp.issues.filter(Issue.status.in_(['Resolved', 'Closed'])).count()
        in_progress = sp.issues.filter(Issue.status == 'In Progress').count()
        open_count = sp.issues.filter(Issue.status == 'Open').count()
        percent = int((closed_or_resolved / total * 100)) if total > 0 else 0
        sprint_data.append({
            'sprint': sp,
            'total': total,
            'completed': closed_or_resolved,
            'in_progress': in_progress,
            'open': open_count,
            'percent': percent,
            'issues': sp.issues.all()
        })
        
    return render_template('sprints/list.html', sprint_data=sprint_data, projects=projects, selected_project_id=project_id)


@sprints_bp.route('/new', methods=['POST'])
@login_required
def create_sprint():
    user = get_current_user()
    if user.role not in [Role.ADMIN, Role.PROJECT_MANAGER]:
        flash('Permission Denied: Only Admins and Project Managers can create sprints.', 'danger')
        return redirect(url_for('sprints.list_sprints'))
        
    project_id = request.form.get('project_id', type=int)
    name = request.form.get('name', '').strip()
    goal = request.form.get('goal', '').strip()
    start_date_str = request.form.get('start_date')
    end_date_str = request.form.get('end_date')
    
    if not project_id or not name:
        flash('Project and Sprint Name are required.', 'danger')
        return redirect(url_for('sprints.list_sprints'))
        
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else None
    
    sprint = Sprint(
        project_id=project_id,
        name=name,
        goal=goal,
        start_date=start_date,
        end_date=end_date,
        status='Active'
    )
    db.session.add(sprint)
    db.session.commit()
    
    flash(f'Sprint "{sprint.name}" created successfully.', 'success')
    return redirect(url_for('sprints.list_sprints', project_id=project_id))


@sprints_bp.route('/<int:sprint_id>/status', methods=['POST'])
@login_required
def update_status(sprint_id):
    user = get_current_user()
    if user.role not in [Role.ADMIN, Role.PROJECT_MANAGER]:
        flash('Permission Denied: Only Admins and Project Managers can manage sprint status.', 'danger')
        return redirect(url_for('sprints.list_sprints'))
        
    sprint = Sprint.query.get_or_404(sprint_id)
    new_status = request.form.get('status')
    if new_status in ['Planned', 'Active', 'Completed']:
        sprint.status = new_status
        db.session.commit()
        flash(f'Sprint "{sprint.name}" status updated to {new_status}.', 'success')
        
    return redirect(url_for('sprints.list_sprints', project_id=sprint.project_id))

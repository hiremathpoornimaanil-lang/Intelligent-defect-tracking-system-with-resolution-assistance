import re
from datetime import datetime
from flask import Blueprint, request, jsonify
from models import db, Issue, Project, User, Sprint, Comment, ActivityLog, GitHubCommit, Role, IssueStatus
from ai_assistant import IntelligentAssistant

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'BugFlow Intelligent Defect Tracker API',
        'timestamp': datetime.utcnow().isoformat()
    })

# ----------------- ISSUES REST API -----------------
@api_bp.route('/issues', methods=['GET'])
def get_issues():
    query = Issue.query
    
    project_id = request.args.get('project_id', type=int)
    if project_id:
        query = query.filter_by(project_id=project_id)
        
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
        
    severity = request.args.get('severity')
    if severity:
        query = query.filter_by(severity=severity)
        
    priority = request.args.get('priority')
    if priority:
        query = query.filter_by(priority=priority)
        
    module = request.args.get('module')
    if module:
        query = query.filter_by(affected_module=module)
        
    issues = query.order_by(Issue.created_at.desc()).all()
    return jsonify({
        'count': len(issues),
        'issues': [i.to_dict() for i in issues]
    })


@api_bp.route('/issues/<int:issue_id>', methods=['GET'])
def get_issue(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    data = issue.to_dict()
    data['comments'] = [c.to_dict() for c in issue.comments.order_by(Comment.created_at.asc()).all()]
    data['attachments'] = [a.to_dict() for a in issue.attachments.all()]
    data['activity_logs'] = [l.to_dict() for l in issue.activity_logs.order_by(ActivityLog.timestamp.desc()).all()]
    data['github_commits'] = [gc.to_dict() for gc in issue.github_commits.all()]
    return jsonify(data)


@api_bp.route('/issues', methods=['POST'])
def create_issue_api():
    payload = request.get_json() or {}
    title = payload.get('title', '').strip()
    description = payload.get('description', '').strip()
    project_id = payload.get('project_id')
    reporter_id = payload.get('reporter_id')
    
    if not title or not description or not project_id or not reporter_id:
        return jsonify({'error': 'Fields title, description, project_id, and reporter_id are required.'}), 400
        
    project = Project.query.get(project_id)
    if not project:
        return jsonify({'error': 'Project not found'}), 404
        
    reporter = User.query.get(reporter_id)
    if not reporter:
        return jsonify({'error': 'Reporter not found'}), 404

    last_issue = Issue.query.filter_by(project_id=project_id).order_by(Issue.id.desc()).first()
    next_number = (last_issue.id + 100) if last_issue else 101
    issue_key = f"{project.key}-{next_number}"
    
    issue = Issue(
        issue_key=issue_key,
        title=title,
        description=description,
        issue_type=payload.get('issue_type', 'Bug'),
        severity=payload.get('severity', 'Medium'),
        priority=payload.get('priority', 'Medium'),
        status=IssueStatus.OPEN,
        affected_module=payload.get('affected_module', 'General'),
        project_id=project_id,
        reporter_id=reporter_id,
        assignee_id=payload.get('assignee_id'),
        sprint_id=payload.get('sprint_id')
    )
    db.session.add(issue)
    db.session.flush()
    
    log = ActivityLog(
        issue_id=issue.id,
        user_id=reporter_id,
        action='Created',
        field_name='issue',
        old_value=None,
        new_value=f'Issue {issue.issue_key} created via REST API'
    )
    db.session.add(log)
    db.session.commit()
    
    return jsonify({
        'message': 'Issue created successfully',
        'issue': issue.to_dict()
    }), 201


@api_bp.route('/issues/<int:issue_id>/status', methods=['PATCH'])
def update_status_api(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    payload = request.get_json() or {}
    new_status = payload.get('status')
    user_id = payload.get('user_id')
    
    if not new_status:
        return jsonify({'error': 'status field is required'}), 400
        
    if not IssueStatus.is_valid_transition(issue.status, new_status):
        return jsonify({
            'error': f'Invalid status transition rejected: Cannot transition from {issue.status} to {new_status}.',
            'allowed_transitions': IssueStatus.VALID_TRANSITIONS.get(issue.status, [])
        }), 422
        
    old_status = issue.status
    issue.status = new_status
    issue.updated_at = datetime.utcnow()
    
    log = ActivityLog(
        issue_id=issue.id,
        user_id=user_id,
        action='Status Changed',
        field_name='status',
        old_value=old_status,
        new_value=new_status
    )
    db.session.add(log)
    db.session.commit()
    
    return jsonify({
        'message': f'Status updated to {new_status}',
        'issue': issue.to_dict()
    })


@api_bp.route('/issues/<int:issue_id>/comments', methods=['POST'])
def add_comment_api(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    payload = request.get_json() or {}
    content = payload.get('content', '').strip()
    user_id = payload.get('user_id')
    
    if not content or not user_id:
        return jsonify({'error': 'content and user_id are required'}), 400
        
    comment = Comment(
        issue_id=issue.id,
        user_id=user_id,
        content=content
    )
    db.session.add(comment)
    db.session.commit()
    
    return jsonify({
        'message': 'Comment added',
        'comment': comment.to_dict()
    }), 201


# ----------------- PROJECTS REST API -----------------
@api_bp.route('/projects', methods=['GET'])
def get_projects():
    projects = Project.query.all()
    return jsonify([p.to_dict() for p in projects])


@api_bp.route('/projects', methods=['POST'])
def create_project_api():
    payload = request.get_json() or {}
    name = payload.get('name', '').strip()
    key = payload.get('key', '').strip().upper()
    description = payload.get('description', '').strip()
    
    if not name or not key:
        return jsonify({'error': 'name and key are required'}), 400
        
    if Project.query.filter_by(key=key).first():
        return jsonify({'error': f'Project key {key} already exists'}), 409
        
    project = Project(name=name, key=key, description=description)
    db.session.add(project)
    db.session.commit()
    return jsonify(project.to_dict()), 201


# ----------------- SPRINTS REST API -----------------
@api_bp.route('/sprints', methods=['GET'])
def get_sprints():
    project_id = request.args.get('project_id', type=int)
    query = Sprint.query
    if project_id:
        query = query.filter_by(project_id=project_id)
    sprints = query.all()
    return jsonify([s.to_dict() for s in sprints])


# ----------------- INTELLIGENT ASSISTANT API -----------------
@api_bp.route('/ai/analyze', methods=['POST'])
def ai_analyze_issue():
    payload = request.get_json() or {}
    title = payload.get('title', '')
    description = payload.get('description', '')
    project_id = payload.get('project_id')
    
    if not title:
        return jsonify({'error': 'title is required for AI analysis'}), 400
        
    analysis = IntelligentAssistant.analyze_issue(title, description)
    
    duplicates = []
    if project_id:
        duplicates = IntelligentAssistant.find_duplicate_issues(title, description, project_id)
        
    return jsonify({
        'triage': analysis,
        'potential_duplicates': duplicates
    })


# ----------------- GITHUB WEBHOOK INTEGRATION -----------------
@api_bp.route('/github/webhook', methods=['POST'])
def github_webhook():
    """
    GitHub push webhook receiver.
    Extracts commit information and references (e.g., 'Fixes #BF-101', 'Refs #BF-102').
    Automatically links commits to defects and transitions status where appropriate.
    """
    event = request.headers.get('X-GitHub-Event', 'push')
    payload = request.get_json() or {}
    
    commits = payload.get('commits', [])
    repository = payload.get('repository', {})
    repo_name = repository.get('full_name', 'default/repo')
    branch = payload.get('ref', 'refs/heads/main').replace('refs/heads/', '')
    
    processed_links = []
    
    # Regex to capture issue keys like #BF-101 or fixes BF-101
    pattern = re.compile(r'(?:(?:fixes|fix|fixed|close|closes|closed|refs|ref)\s+)?#?([A-Z]{2,10}-\d+)', re.IGNORECASE)
    
    for c in commits:
        commit_hash = c.get('id', '')
        message = c.get('message', '')
        author = c.get('author', {}).get('name', 'GitHub Committer')
        url = c.get('url', f"https://github.com/{repo_name}/commit/{commit_hash}")
        
        matches = pattern.findall(message)
        for issue_key in set(matches):
            issue = Issue.query.filter_by(issue_key=issue_key.upper()).first()
            if issue:
                # Prevent duplicate linking of same commit
                existing = GitHubCommit.query.filter_by(issue_id=issue.id, commit_hash=commit_hash).first()
                if not existing:
                    gh_commit = GitHubCommit(
                        issue_id=issue.id,
                        commit_hash=commit_hash,
                        commit_message=message,
                        author_name=author,
                        commit_url=url,
                        branch=branch
                    )
                    db.session.add(gh_commit)
                    
                    # Log activity
                    log = ActivityLog(
                        issue_id=issue.id,
                        user_id=None,
                        action='GitHub Commit Linked',
                        field_name='github_commit',
                        old_value=None,
                        new_value=f'Synced GitHub commit [{commit_hash[:7]}] on branch {branch}'
                    )
                    db.session.add(log)
                    
                    # Auto-advance status if commit signals resolution
                    lower_msg = message.lower()
                    if any(k in lower_msg for k in ['fix', 'fixes', 'fixed', 'close', 'closes', 'closed']):
                        if issue.status in [IssueStatus.OPEN, IssueStatus.IN_PROGRESS]:
                            old_st = issue.status
                            issue.status = IssueStatus.READY_FOR_TESTING
                            auto_log = ActivityLog(
                                issue_id=issue.id,
                                user_id=None,
                                action='Status Changed',
                                field_name='status',
                                old_value=old_st,
                                new_value=IssueStatus.READY_FOR_TESTING
                            )
                            db.session.add(auto_log)
                            
                    processed_links.append({
                        'issue_key': issue.issue_key,
                        'commit_hash': commit_hash[:7],
                        'status': issue.status
                    })
                    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'event': event,
        'linked_commits_count': len(processed_links),
        'linked': processed_links
    }), 200

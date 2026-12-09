import re
from typing import Dict, List, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from models import Issue

MODULE_KEYWORDS = {
    'Auth': ['login', 'logout', 'password', 'jwt', 'token', 'session', 'oauth', 'credential', 'auth', 'permission', 'unauthorized', 'forbidden', 'signup', 'register'],
    'UI': ['button', 'css', 'style', 'color', 'layout', 'responsive', 'modal', 'alignment', 'font', 'bootstrap', 'ui', 'frontend', 'navbar', 'render', 'display', 'screen'],
    'Backend': ['service', 'logic', 'controller', 'worker', 'celery', 'background', 'crash', 'exception', 'server', 'nullpointer', 'traceback', 'internal'],
    'Database': ['sql', 'query', 'postgres', 'sqlite', 'table', 'migration', 'foreign key', 'constraint', 'deadlock', 'transaction', 'orm', 'database', 'db'],
    'API': ['endpoint', 'rest', 'json', 'post', 'get', 'put', 'delete', 'http', 'status code', 'payload', 'header', 'cors', 'api'],
    'Payment': ['stripe', 'paypal', 'checkout', 'card', 'billing', 'invoice', 'payment', 'currency', 'transaction', 'refund'],
    'Reporting': ['chart', 'export', 'csv', 'pdf', 'analytics', 'metrics', 'report', 'dashboard', 'graph', 'data view'],
    'Notification': ['email', 'sms', 'push', 'alert', 'smtp', 'bell', 'message', 'notify']
}

SEVERITY_KEYWORDS = {
    'Critical': ['crash', 'fatal', 'data loss', 'security', 'vulnerability', 'exploit', 'breach', 'deadlock', 'segfault', 'down', 'critical', 'unhandled exception', 'corruption'],
    'High': ['timeout', '500', 'slow', 'memory leak', 'broken', 'regression', 'fails consistently', 'cannot complete', 'calculation error', 'leak'],
    'Medium': ['incorrect', 'unexpected', 'warning', 'delayed', 'missing validation', 'intermittent', 'formatting error'],
    'Low': ['typo', 'cosmetic', 'color', 'spacing', 'padding', 'alignment', 'minor', 'tooltip', 'spelling', 'label']
}

PRIORITY_KEYWORDS = {
    'Urgent': ['production', 'blocker', 'urgent', 'immediately', 'p0', 'asap', 'release blocking', 'customer blocking'],
    'High': ['important', 'p1', 'high priority', 'next release', 'sprint blocker', 'major'],
    'Medium': ['medium', 'standard', 'normal', 'p2', 'moderate'],
    'Low': ['nice to have', 'low priority', 'p3', 'minor', 'when possible', 'trivial']
}

RCA_PATTERNS = [
    {
        'pattern': r'(nullpointer|none type|attributeerror|null reference|\'NoneType\' object has no attribute)',
        'cause': 'Null/None Reference Dereference',
        'details': 'An object or variable was accessed before being instantiated or after evaluating to None/null.',
        'fix': 'Add defensive null-checks or optional chaining before accessing nested attributes.'
    },
    {
        'pattern': r'(integrityerror|foreign key|unique constraint|database locked|duplicate key)',
        'cause': 'Database Constraint or Concurrency Conflict',
        'details': 'A database write operation violated a uniqueness, non-null, or foreign-key constraint, or experienced a write lock.',
        'fix': 'Validate data presence and uniqueness before commit; wrap critical writes in transactions with retry mechanisms.'
    },
    {
        'pattern': r'(cors|cross-origin|preflight|access-control-allow-origin)',
        'cause': 'CORS Configuration Failure',
        'details': 'The server rejected cross-origin requests from the client domain or missing allowed headers.',
        'fix': 'Configure CORS middleware to permit required client origins, headers, and HTTP methods.'
    },
    {
        'pattern': r'(401|403|unauthorized|forbidden|jwt expired|token invalid)',
        'cause': 'Authentication/Authorization Failure',
        'details': 'Request failed due to missing, expired, or improperly decoded credentials, or insufficient user role permissions.',
        'fix': 'Verify JWT token validity, refresh token rotation, and check role-based access control annotations.'
    },
    {
        'pattern': r'(timeout|gateway timeout|504|socket hang up|connection refused)',
        'cause': 'Network Latency or Service Unavailability',
        'details': 'The upstream API or database connection did not respond within the allocated timeout interval.',
        'fix': 'Increase connection timeout tolerances, check network routing, and implement circuit breakers.'
    },
    {
        'pattern': r'(out of memory|memory leak|heap space|high cpu)',
        'cause': 'Resource Exhaustion',
        'details': 'The process consumed excessive memory or CPU cycles due to unbounded collections or unclosed streams.',
        'fix': 'Profile memory allocation, paginate large queries, and close open file or socket handles.'
    }
]


class IntelligentAssistant:
    """Intelligent Defect Assistant for BugFlow."""

    @staticmethod
    def analyze_issue(title: str, description: str) -> Dict[str, Any]:
        """Auto-triage an issue: predicts module, severity, priority, and issue type."""
        combined_text = f"{title} {description}".lower()

        # 1. Module Detection
        detected_module = 'General'
        max_module_hits = 0
        for module, keywords in MODULE_KEYWORDS.items():
            hits = sum(1 for kw in keywords if re.search(r'\b' + re.escape(kw) + r'\b', combined_text))
            if hits > max_module_hits:
                max_module_hits = hits
                detected_module = module

        # 2. Severity Detection
        detected_severity = 'Medium'
        for severity in ['Critical', 'High', 'Low']:  # Check extremes first
            if any(re.search(r'\b' + re.escape(kw) + r'\b', combined_text) for kw in SEVERITY_KEYWORDS[severity]):
                detected_severity = severity
                break

        # 3. Priority Detection
        detected_priority = 'Medium'
        for priority in ['Urgent', 'High', 'Low']:
            if any(re.search(r'\b' + re.escape(kw) + r'\b', combined_text) for kw in PRIORITY_KEYWORDS[priority]):
                detected_priority = priority
                break
        # If severity is critical, priority defaults to Urgent
        if detected_severity == 'Critical' and detected_priority != 'Urgent':
            detected_priority = 'Urgent'

        # 4. Issue Type Detection
        detected_type = 'Bug'
        if any(w in combined_text for w in ['feature', 'new requirement', 'implement', 'add support for', 'allow user to']):
            detected_type = 'Feature'
        elif any(w in combined_text for w in ['refactor', 'cleanup', 'optimize', 'improve performance', 'speed up']):
            detected_type = 'Improvement'
        elif any(w in combined_text for w in ['task', 'chore', 'update docs', 'ci/cd', 'pipeline']):
            detected_type = 'Task'

        # 5. Root Cause & Recommendations
        rca_info = IntelligentAssistant.diagnose_root_cause(title, description)
        test_cases = IntelligentAssistant.generate_test_cases(title, detected_module)

        return {
            'predicted_module': detected_module,
            'predicted_severity': detected_severity,
            'predicted_priority': detected_priority,
            'predicted_type': detected_type,
            'root_cause_analysis': rca_info,
            'suggested_test_cases': test_cases
        }

    @staticmethod
    def find_duplicate_issues(title: str, description: str, project_id: int, current_issue_id: int = None) -> List[Dict[str, Any]]:
        """Identify potentially duplicate or closely related issues using TF-IDF and Cosine Similarity."""
        query = Issue.query.filter_by(project_id=project_id)
        if current_issue_id:
            query = query.filter(Issue.id != current_issue_id)
            
        existing_issues = query.all()
        if not existing_issues:
            return []

        target_text = f"{title} {description}"
        corpus = [f"{i.title} {i.description}" for i in existing_issues]

        try:
            vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
            tfidf_matrix = vectorizer.fit_transform([target_text] + corpus)
            similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()

            results = []
            for idx, score in enumerate(similarities):
                if score >= 0.20:  # 20% similarity threshold
                    matched_issue = existing_issues[idx]
                    results.append({
                        'id': matched_issue.id,
                        'issue_key': matched_issue.issue_key,
                        'title': matched_issue.title,
                        'status': matched_issue.status,
                        'similarity_pct': round(float(score) * 100, 1),
                        'severity': matched_issue.severity,
                        'priority': matched_issue.priority
                    })

            # Sort by highest similarity first
            results.sort(key=lambda x: x['similarity_pct'], reverse=True)
            return results[:5]  # Top 5 most similar
        except Exception:
            return []

    @staticmethod
    def diagnose_root_cause(title: str, description: str) -> Dict[str, str]:
        """Pattern-matching diagnostics for stack traces, errors, and symptom descriptions."""
        text = f"{title}\n{description}".lower()

        for pattern_info in RCA_PATTERNS:
            if re.search(pattern_info['pattern'], text, re.IGNORECASE):
                return {
                    'cause': pattern_info['cause'],
                    'details': pattern_info['details'],
                    'recommended_fix': pattern_info['fix']
                }

        # Default fallback
        return {
            'cause': 'Functional Logic Discrepancy',
            'details': 'The application executed an unexpected code path or received unexpected user input parameters.',
            'recommended_fix': 'Verify input validation boundaries, review method preconditions, and inspect server application logs.'
        }

    @staticmethod
    def generate_test_cases(title: str, module: str) -> List[Dict[str, str]]:
        """Generates structured QA verification scenarios for testers."""
        return [
            {
                'type': 'Positive Test',
                'description': f'Verify standard operational flow for {title} under valid input parameters.',
                'expected': f'{module} module completes requested operation with HTTP 200/Success state.'
            },
            {
                'type': 'Negative / Boundary Test',
                'description': f'Provide null, malformed, or out-of-range inputs to test validation safeguards for {title}.',
                'expected': 'System rejects request gracefully with descriptive error message without crashing.'
            },
            {
                'type': 'Regression Verification',
                'description': f'Execute end-to-end integration flow involving {module} and dependent services.',
                'expected': 'Related workflows remain functional with zero performance or data integrity regressions.'
            }
        ]

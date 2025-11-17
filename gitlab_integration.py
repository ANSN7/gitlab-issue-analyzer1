import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
GITLAB_TOKEN = os.getenv('GITLAB_TOKEN')

# Your specific project path
PROJECT_PATH = os.getenv('GITLAB_PROJECT_PATH')
if not PROJECT_PATH:
    raise ValueError("GITLAB_PROJECT_PATH environment variable is not set")

def fetch_acm_open_issues() -> list:
    """Fetch open issues from the ACM project at Eclipse GitLab.
    
    Returns:
        A list of open issues with their details
    """

    project_identifier = PROJECT_PATH.replace('/', '%2F')
    
    # Eclipse GitLab API endpoint
    url = f"https://gitlab.eclipse.org/api/v4/projects/{project_identifier}/issues"
    
    # Set up headers with Private Token
    headers = {
        'PRIVATE-TOKEN': GITLAB_TOKEN
    }
    
    # Query parameters - only opened issues
    params = {
        'state': 'opened',
        'per_page': 100,
        'order_by': 'created_at',
        'sort': 'desc'
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        issues_data = response.json()
        
        # Format the issues data
        issues = []
        for issue in issues_data:
            issue_info = {
                'iid': issue['iid'],  # Issue number (#1, #2, etc.)
                'title': issue['title'],
                'description': issue.get('description', ''),
                'state': issue['state'],
                'author': issue['author']['name'],
                'author_username': issue['author']['username'],
                'created_at': issue['created_at'],
                'updated_at': issue['updated_at'],
                'labels': issue.get('labels', []),
                'assignees': [a['name'] for a in issue.get('assignees', [])],
                'assignee_usernames': [a['username'] for a in issue.get('assignees', [])],
                'web_url': issue['web_url'],
                'due_date': issue.get('due_date'),
            }
            issues.append(issue_info)
        
        print(f"✓ Successfully fetched {len(issues)} open issues from ACM project")
        return issues
        
    except requests.exceptions.HTTPError as e:
        print(f"✗ HTTP Error: {e}")
        if e.response.status_code == 401:
            print("  → Check your GITLAB_TOKEN is valid")
        elif e.response.status_code == 404:
            print("  → Check you have access to this project")
        print(f"  Response: {e.response.text}")
        return None
    except Exception as e:
        print(f"✗ Error fetching issues: {str(e)}")
        return None


def fetch_gitlab_issue_details(issue_number: int) -> dict:
    """Fetch detailed information about a specific GitLab issue including discussions.
    
    Args:
        issue_number: The issue IID (internal ID shown in GitLab)
        
    Returns:
        A dictionary containing issue details and all discussions/comments
    """
    
    project_identifier = PROJECT_PATH.replace('/', '%2F')
    
    # Eclipse GitLab API endpoints
    issue_url = f"https://gitlab.eclipse.org/api/v4/projects/{project_identifier}/issues/{issue_number}"
    notes_url = f"https://gitlab.eclipse.org/api/v4/projects/{project_identifier}/issues/{issue_number}/notes"
    
    headers = {'PRIVATE-TOKEN': GITLAB_TOKEN}
    
    try:
        # Fetch issue details
        issue_response = requests.get(issue_url, headers=headers)
        issue_response.raise_for_status()
        issue_data = issue_response.json()
        
        # Fetch all notes/comments/discussions
        notes_response = requests.get(notes_url, headers=headers, params={'per_page': 100})
        notes_response.raise_for_status()
        notes_data = notes_response.json()
        
        # Format the complete issue information
        issue_details = {
            'iid': issue_data['iid'],
            'title': issue_data['title'],
            'description': issue_data.get('description', ''),
            'state': issue_data['state'],
            'author': {
                'name': issue_data['author']['name'],
                'username': issue_data['author']['username']
            },
            'created_at': issue_data['created_at'],
            'updated_at': issue_data['updated_at'],
            'closed_at': issue_data.get('closed_at'),
            'labels': issue_data.get('labels', []),
            'assignees': [{'name': a['name'], 'username': a['username']} 
                         for a in issue_data.get('assignees', [])],
            'milestone': issue_data.get('milestone', {}).get('title') if issue_data.get('milestone') else None,
            'due_date': issue_data.get('due_date'),
            'web_url': issue_data['web_url'],
            'upvotes': issue_data.get('upvotes', 0),
            'downvotes': issue_data.get('downvotes', 0),
            'time_stats': issue_data.get('time_stats', {}),
            'discussions': []
        }
        
        # Process all notes/comments
        for note in notes_data:
            if note.get('system', False):
                continue  # Skip system notes
            
            discussion_item = {
                'id': note['id'],
                'author': note['author']['name'],
                'author_username': note['author']['username'],
                'body': note['body'],
                'created_at': note['created_at'],
                'updated_at': note['updated_at']
            }
            issue_details['discussions'].append(discussion_item)
        
        print(f"✓ Successfully fetched issue #{issue_number} with {len(issue_details['discussions'])} comments")
        return issue_details
        
    except requests.exceptions.HTTPError as e:
        print(f"✗ HTTP Error fetching issue: {e}")
        if e.response.status_code == 404:
            print(f"  → Issue #{issue_number} not found")
        print(f"  Response: {e.response.text}")
        return None
    except Exception as e:
        print(f"✗ Error fetching issue details: {str(e)}")
        return None

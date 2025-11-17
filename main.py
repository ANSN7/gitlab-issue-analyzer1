import sys
import os
import traceback
from typing import Any, List, Dict
from mcp.server.fastmcp import FastMCP
from gitlab_integration import fetch_gitlab_issue_details, fetch_acm_open_issues
from notion_client import Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize MCP Server as global variable (required for MCP tooling)
mcp = FastMCP("gitlab_issue_analysis")
print("MCP Server initialized", file=sys.stderr)

class GitLabIssueAnalyzer:
    def __init__(self):
        # Initialize Notion client
        self._init_notion()
        
        # Register MCP tools
        self._register_tools()
    
    def _init_notion(self):
        """Initialize the Notion client with API key and page ID."""
        try:
            self.notion_api_key = os.getenv("NOTION_API_KEY")
            self.notion_page_id = os.getenv("NOTION_PAGE_ID")
            
            if not self.notion_api_key or not self.notion_page_id:
                raise ValueError("Missing Notion API key or page ID in environment variables")
            
            self.notion = Client(auth=self.notion_api_key)
            print(f"Notion client initialized successfully", file=sys.stderr)
            print(f"Using Notion page ID: {self.notion_page_id}", file=sys.stderr)
        except Exception as e:
            print(f"Error initializing Notion client: {str(e)}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            sys.exit(1)

    def _register_tools(self):
        """Register MCP tools for GitLab issue analysis."""
        
        @mcp.tool()
        async def fetch_gitlab_issue(issue_number: int) -> Dict[str, Any]:
            """Fetch complete details of a GitLab issue including all discussions and comments.
            
            Args:
                issue_number: The issue IID number (e.g., 42 for issue #42)
                
            Returns:
                Complete issue details with title, description, discussions, assignees, labels, etc.
            """
            print(f"Fetching GitLab issue #{issue_number} from ACM project", file=sys.stderr)
            try:
                issue_details = fetch_gitlab_issue_details(issue_number)
                if issue_details is None:
                    print(f"No issue found for #{issue_number}", file=sys.stderr)
                    return {}
                print(f"Successfully fetched issue #{issue_number} with {len(issue_details.get('discussions', []))} comments", file=sys.stderr)
                return issue_details
            except Exception as e:
                print(f"Error fetching GitLab issue: {str(e)}", file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                return {}

        @mcp.tool()
        async def list_open_gitlab_issues() -> List[Dict[str, Any]]:
            """List all open issues from the ACM GitLab project.
            
            Returns:
                List of open issues with basic information (iid, title, assignees, labels)
            """
            print("Fetching all open issues from ACM project", file=sys.stderr)
            try:
                issues = fetch_acm_open_issues()
                if issues is None:
                    print("Failed to fetch issues", file=sys.stderr)
                    return []
                print(f"Successfully fetched {len(issues)} open issues", file=sys.stderr)
                return issues
            except Exception as e:
                print(f"Error fetching open issues: {str(e)}", file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                return []

        @mcp.tool()
        async def save_issue_analysis_to_notion(
            issue_number: int,
            issue_title: str,
            summary: str,
            suggestions: str,
            solution_steps: str,
            issue_url: str = ""
        ) -> str:
            """Save GitLab issue analysis, summary, and solution to Notion.
            
            Args:
                issue_number: The issue IID number
                issue_title: The title of the issue
                summary: A summary of the issue and discussions
                suggestions: Suggestions for solving the issue
                solution_steps: Step-by-step solution approach
                issue_url: Optional URL to the GitLab issue
                
            Returns:
                Success or error message
            """
            print(f"Creating Notion page for issue #{issue_number}", file=sys.stderr)
            try:
                page_title = f"Issue #{issue_number}: {issue_title}"
                
                # Build Notion blocks with rich formatting
                blocks = [
                    {
                        "object": "block",
                        "type": "heading_1",
                        "heading_1": {
                            "rich_text": [{"type": "text", "text": {"content": f"Issue #{issue_number}"}}]
                        }
                    },
                    {
                        "object": "block",
                        "type": "heading_2",
                        "heading_2": {
                            "rich_text": [{"type": "text", "text": {"content": issue_title}}]
                        }
                    }
                ]
                
                # Add issue URL if provided
                if issue_url:
                    blocks.append({
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{
                                "type": "text",
                                "text": {"content": "🔗 ", "link": None}
                            }, {
                                "type": "text",
                                "text": {"content": "View on GitLab", "link": {"url": issue_url}}
                            }]
                        }
                    })
                    blocks.append({
                        "object": "block",
                        "type": "divider",
                        "divider": {}
                    })
                
                # Add Summary section
                blocks.extend([
                    {
                        "object": "block",
                        "type": "heading_2",
                        "heading_2": {
                            "rich_text": [{"type": "text", "text": {"content": "📋 Summary"}}]
                        }
                    },
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"type": "text", "text": {"content": summary}}]
                        }
                    },
                    {
                        "object": "block",
                        "type": "divider",
                        "divider": {}
                    }
                ])
                
                # Add Suggestions section
                blocks.extend([
                    {
                        "object": "block",
                        "type": "heading_2",
                        "heading_2": {
                            "rich_text": [{"type": "text", "text": {"content": "💡 Suggestions"}}]
                        }
                    },
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"type": "text", "text": {"content": suggestions}}]
                        }
                    },
                    {
                        "object": "block",
                        "type": "divider",
                        "divider": {}
                    }
                ])
                
                # Add Solution Steps section
                blocks.extend([
                    {
                        "object": "block",
                        "type": "heading_2",
                        "heading_2": {
                            "rich_text": [{"type": "text", "text": {"content": "✅ Solution Steps"}}]
                        }
                    },
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"type": "text", "text": {"content": solution_steps}}]
                        }
                    }
                ])
                
                # Create the Notion page
                page = self.notion.pages.create(
                    parent={"type": "page_id", "page_id": self.notion_page_id},
                    properties={
                        "title": {
                            "title": [{"text": {"content": page_title}}]
                        }
                    },
                    children=blocks
                )
                
                success_msg = f"✓ Notion page created successfully for issue #{issue_number}!"
                print(success_msg, file=sys.stderr)
                return success_msg
                
            except Exception as e:
                error_msg = f"✗ Error creating Notion page: {str(e)}"
                print(error_msg, file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                return error_msg

    def run_server(self):
        """Start the MCP server."""
        try:
            print("Running MCP Server for GitLab Issue Analysis...", file=sys.stderr)
            mcp.run(transport="stdio")
        except Exception as e:
            print(f"Fatal Error in MCP Server: {str(e)}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    analyzer = GitLabIssueAnalyzer()
    analyzer.run_server()
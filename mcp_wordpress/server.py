import os
import requests
from dotenv import load_dotenv
from fastmcp import FastMCP

# Load environment variables
load_dotenv()

WP_URL = os.getenv("WP_URL", "").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

# Initialize FastMCP server
mcp = FastMCP("WordPress MCP Server")

def get_auth():
    return (WP_USERNAME, WP_APP_PASSWORD)

@mcp.tool()
def create_wp_post(title: str, content: str, status: str = "draft") -> str:
    """
    Creates a new post on the WordPress site.
    
    Args:
        title: The title of the post.
        content: The HTML content of the post.
        status: The post status (e.g., 'draft', 'publish'). Defaults to 'draft'.
        
    Returns:
        A string indicating success or failure, with the post URL if successful.
    """
    if not WP_URL or not WP_USERNAME or not WP_APP_PASSWORD:
        return "Error: WordPress API credentials are not set in the .env file."
        
    endpoint = f"{WP_URL}/wp-json/wp/v2/posts"
    
    payload = {
        "title": title,
        "content": content,
        "status": status
    }
    
    try:
        response = requests.post(
            endpoint,
            auth=get_auth(),
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code in (200, 201):
            data = response.json()
            post_link = data.get("link")
            return f"Success! Post created with status '{status}'. Link: {post_link}"
        else:
            return f"Failed to create post. Status code: {response.status_code}. Response: {response.text}"
            
    except Exception as e:
        return f"An error occurred: {str(e)}"

@mcp.tool()
def list_wp_posts(limit: int = 5) -> str:
    """
    Lists the most recent posts from the WordPress site.
    
    Args:
        limit: Number of posts to retrieve. Defaults to 5.
        
    Returns:
        A formatted string containing the recent posts.
    """
    if not WP_URL:
        return "Error: WordPress URL is not set in the .env file."
        
    endpoint = f"{WP_URL}/wp-json/wp/v2/posts?per_page={limit}"
    
    try:
        response = requests.get(endpoint)
        if response.status_code == 200:
            posts = response.json()
            if not posts:
                return "No posts found."
                
            result = ["Recent Posts:"]
            for p in posts:
                title = p.get('title', {}).get('rendered', 'Untitled')
                status = p.get('status', 'unknown')
                link = p.get('link', '')
                result.append(f"- [{status}] {title}: {link}")
            return "\n".join(result)
        else:
            return f"Failed to fetch posts. Status code: {response.status_code}. Response: {response.text}"
    except Exception as e:
        return f"An error occurred: {str(e)}"

if __name__ == "__main__":
    # Start the MCP server
    mcp.run()

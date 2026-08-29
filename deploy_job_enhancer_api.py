import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("Deploying Server-Side Job Enhancer Snippet...")

php_code = """
add_action('rest_api_init', function () {
    register_rest_route('tj360/v1', '/enrich-job', array(
        'methods' => 'POST',
        'callback' => 'tj360_server_enrich_job',
        'permission_callback' => function () {
            return current_user_can('edit_posts');
        }
    ));
});

function tj360_server_enrich_job($request) {
    $params = $request->get_json_params();
    $post_id = isset($params['post_id']) ? intval($params['post_id']) : 0;
    $content = isset($params['content']) ? $params['content'] : '';
    
    if (!$post_id || empty($content)) {
        return new WP_Error('invalid_data', 'Missing post_id or content', array('status' => 400));
    }
    
    $updated = wp_update_post(array(
        'ID' => $post_id,
        'post_content' => $content
    ));
    
    if (is_wp_error($updated)) {
        return new WP_Error('update_failed', $updated->get_error_message(), array('status' => 500));
    }
    
    return array('success' => true, 'post_id' => $updated);
}
"""

payload = {
    "name": "TJ360 Server-Side Job Enhancer API",
    "desc": "Bypasses LiteSpeed WAF to allow server-side enrichment of job_listing posts.",
    "code": php_code,
    "active": True,
    "scope": "global"
}

res = requests.post(f"{WP_URL}/wp-json/code-snippets/v1/snippets", headers=headers, auth=auth, json=payload)
print(f"Deploy status: {res.status_code}")
if res.status_code in [200, 201]:
    print("Snippet deployed successfully!")

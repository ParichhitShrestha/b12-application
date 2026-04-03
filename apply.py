import json
import hmac
import hashlib
import urllib.request
import datetime
import os
import sys

# --- 1. PULL CONFIG & SECRETS FROM ENVIRONMENT VARIABLES ---
name = os.environ.get('APPLICANT_NAME')
email = os.environ.get('APPLICANT_EMAIL')
resume_link = os.environ.get('RESUME_LINK')
secret_string = os.environ.get('B12_SIGNING_SECRET')
submission_url = os.environ.get('B12_SUBMISSION_URL')

# Safety check to ensure all variables were actually loaded
if not all([name, email, resume_link, secret_string, submission_url]):
    print("ERROR: Missing one or more required environment variables.")
    sys.exit(1)

secret = secret_string.encode('utf-8')

# --- 2. GATHER GITHUB ACTION ENVIRONMENT VARIABLES ---
repo_name = os.environ.get('GITHUB_REPOSITORY', 'username/repo')
run_id = os.environ.get('GITHUB_RUN_ID', '123')
server_url = os.environ.get('GITHUB_SERVER_URL', 'https://github.com')

repository_link = f"{server_url}/{repo_name}"
action_run_link = f"{repository_link}/actions/runs/{run_id}"

# --- 3. BUILD THE TIMESTAMP ---
timestamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'

# --- 4. CREATE THE DICTIONARY ---
payload_dict = {
    "action_run_link": action_run_link,
    "email": email,
    "name": name,
    "repository_link": repository_link,
    "resume_link": resume_link,
    "timestamp": timestamp
}

# --- 5. FORMAT JSON STRICTLY ---
json_payload = json.dumps(payload_dict, separators=(',', ':'), sort_keys=True)
encoded_payload = json_payload.encode('utf-8')

# --- 6. CALCULATE HMAC-SHA256 SIGNATURE ---
hex_digest = hmac.new(secret, encoded_payload, hashlib.sha256).hexdigest()
signature_header = f"sha256={hex_digest}"

# --- 7. SEND THE POST REQUEST ---
req = urllib.request.Request(submission_url, data=encoded_payload, method='POST')
req.add_header('Content-Type', 'application/json')
req.add_header('X-Signature-256', signature_header)

print("Sending payload to B12...")
print(f"Signature: {signature_header}\n")

try:
    with urllib.request.urlopen(req) as response:
        response_data = response.read().decode('utf-8')
        resp_json = json.loads(response_data)
        
        if resp_json.get("success"):
            print("="*50)
            print("SUCCESS! Here is your receipt:")
            print(resp_json.get("receipt"))
            print("="*50)
        else:
            print(f"Request succeeded but success flag is false: {response_data}")

except urllib.error.HTTPError as e:
    print(f"HTTP Error: {e.code}")
    print(e.read().decode('utf-8'))
    sys.exit(1)
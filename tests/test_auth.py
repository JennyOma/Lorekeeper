
import os
import sys
import json
import time
import secrets
import hashlib
import base64
import webbrowser

from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlencode, urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


CLIENT_ID = os.environ["LOREKEEPER_CLIENT_ID"]
AUTH_URL = os.environ["LOREKEEPER_AUTH_URL"]
API_URL = os.environ["LOREKEEPER_API_URL"]

CALLBACK = "http://localhost:3000/callback"

# Generate temporary PKCE security values
verifier = secrets.token_urlsafe(64)
state = secrets.token_urlsafe(32)

challenge = base64.urlsafe_b64encode(
    hashlib.sha256(verifier.encode()).digest()
).decode().rstrip("=")

result = {}

scope = "openid email lorekeeper/uploads.write"

if "--without-scope" in sys.argv:
    scope = "openid email"


class CallbackHandler(BaseHTTPRequestHandler):

    def log_message(self, *args):
        # Do not log authentication codes
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if parsed.path != "/callback":
            self.send_error(404)
            return

        if params.get("state", [""])[0] != state:
            self.send_error(400, "Invalid state")
            return

        code = params.get("code", [""])[0]

        if not code:
            self.send_error(400, "Sign-in failed")
            return

        result["code"] = code

        self.send_response(200)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Type", "text/plain")
        self.end_headers()

        self.wfile.write(
            b"Sign-in received. Return to VS Code."
        )


# Prepare the secure Cognito sign-in request
params = urlencode({
    "client_id": CLIENT_ID,
    "response_type": "code",
    "redirect_uri": CALLBACK,
    "scope": scope,
    "state": state,
    "code_challenge_method": "S256",
    "code_challenge": challenge
})

login_url = f"{AUTH_URL}/oauth2/authorize?{params}"
print("Cognito sign-in link:", login_url)
# Listen locally for the authentication callback
with HTTPServer(("127.0.0.1", 3000), CallbackHandler) as server:
    server.timeout = 1

    print("Opening Cognito sign-in...")
    webbrowser.open(login_url)

    deadline = time.monotonic() + 300

    while "code" not in result:
        if time.monotonic() > deadline:
            sys.exit("Sign-in timed out.")

        server.handle_request()


# Exchange the authorisation code for tokens
token_request = Request(
    f"{AUTH_URL}/oauth2/token",
    data=urlencode({
        "grant_type": "authorization_code",
        "client_id": CLIENT_ID,
        "code": result["code"],
        "redirect_uri": CALLBACK,
        "code_verifier": verifier
    }).encode(),
    headers={
        "Content-Type": "application/x-www-form-urlencoded"
    },
    method="POST"
)

try:
    with urlopen(token_request, timeout=30) as response:
        tokens = json.load(response)

    print("Authentication successful.")

except HTTPError as error:
    sys.exit(f"Token exchange failed: HTTP {error.code}")

except URLError:
    sys.exit("Unable to contact Cognito.")



# Test the protected upload API
from pathlib import Path

upload_enabled = "--upload" in sys.argv

api_request = Request(
    f"{API_URL}/uploads",
    data=b"{}",
    headers={
        "Authorization": f"Bearer {tokens['access_token']}",
        "Content-Type": "application/json"
    },
    method="POST"
)

try:
    with urlopen(api_request, timeout=30) as response:
        print(f"API response: HTTP {response.status}")
        upload_result = json.load(response)

except HTTPError as error:
    sys.exit(f"API response: HTTP {error.code}")

except URLError:
    sys.exit("Unable to contact API Gateway.")


# Only upload a file when --upload is specified
if upload_enabled:
    file_path = input("Enter the full path to your fictional PDF: ")
    pdf = Path(file_path.strip().strip('"').strip("'"))

    if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
        sys.exit("Please select an existing PDF file.")

    with pdf.open("rb") as file:
        pdf_data = file.read(5 * 1024 * 1024 + 1)

    if not pdf_data or len(pdf_data) > 5 * 1024 * 1024:
        sys.exit("PDF must be between 1 byte and 5 MB.")

    if not pdf_data.startswith(b"%PDF-"):
        sys.exit("The file does not have a PDF header.")

    # Use the temporary upload form returned by Lambda
    upload = upload_result["upload"]
    boundary = secrets.token_hex(24)
    parts = []

    for name, value in upload["fields"].items():
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode()
        )

    parts.append(
        (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; '
            'filename="fictional-document.pdf"\r\n'
            "Content-Type: application/pdf\r\n\r\n"
        ).encode()
    )

    parts.append(pdf_data)
    parts.append(f"\r\n--{boundary}--\r\n".encode())

    upload_request = Request(
        upload["url"],
        data=b"".join(parts),
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}"
        },
        method="POST"
    )

    try:
        with urlopen(upload_request, timeout=30) as response:
            print(f"S3 upload response: HTTP {response.status}")
            print("Fictional PDF uploaded successfully.")

    except HTTPError as error:
        sys.exit(f"S3 upload failed: HTTP {error.code}")

    except URLError:
        sys.exit("Unable to contact Amazon S3.")

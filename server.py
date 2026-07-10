import logging
from flask import Flask, request, redirect, jsonify
import secrets
import string
import jwt
import datetime

# Set up detailed logging
logging.basicConfig(filename='app.log', level=logging.INFO, format='%(asctime)s - SERVER - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

# In-memory storage for our simplistic OAuth2 server
CLIENTS = {
    "my-client-id": {
        "client_secret": "my-super-secret",
        "redirect_uri": "http://localhost:8501/"
    }
}

JWT_SECRET = "super-secret-jwt-key"

AUTH_CODES = {}

def generate_random_string(length=32):
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))

@app.route("/authorize", methods=["GET"])
def authorize():
    client_id = request.args.get("client_id")
    redirect_uri = request.args.get("redirect_uri")
    
    logger.info(f"[AUTHORIZE] Received request from client_id: '{client_id}', redirect_uri: '{redirect_uri}'")
    
    # 1. Validate Client
    if client_id not in CLIENTS:
        logger.warning(f"[AUTHORIZE] Rejected: Invalid client_id '{client_id}'")
        return "Invalid client_id", 400
    if CLIENTS[client_id]["redirect_uri"] != redirect_uri:
        logger.warning(f"[AUTHORIZE] Rejected: Invalid redirect_uri '{redirect_uri}' for client '{client_id}'")
        return "Invalid redirect_uri", 400
        
    logger.info(f"[AUTHORIZE] Client validated successfully.")
    
    # In a real app, you would show a login/consent screen here.
    # For this simple example, we auto-approve and generate a code.
    code = generate_random_string()
    
    # Store the code with the client it was issued to
    AUTH_CODES[code] = client_id
    
    logger.info(f"[AUTHORIZE] Generated Authorization Code: '{code}' for client '{client_id}'. Redirecting user...")
    
    # 2. Redirect back to client with the code
    return redirect(f"{redirect_uri}?code={code}")

@app.route("/token", methods=["POST"])
def token():
    # Can be Form data or JSON depending on client, standard OAuth2 uses form data
    client_id = request.form.get("client_id") or request.json.get("client_id")
    client_secret = request.form.get("client_secret") or request.json.get("client_secret")
    code = request.form.get("code") or request.json.get("code")
    grant_type = request.form.get("grant_type") or request.json.get("grant_type")
    
    logger.info(f"[TOKEN] Received token exchange request. Grant type: '{grant_type}', Client ID: '{client_id}', Client Secret: '{client_secret}', Authorization Code: '{code}'")
    
    if grant_type != "authorization_code":
        logger.error(f"[TOKEN] Rejected: Unsupported grant type '{grant_type}'")
        return jsonify({"error": "unsupported_grant_type"}), 400
        
    # 1. Validate Client credentials
    if client_id not in CLIENTS or CLIENTS[client_id]["client_secret"] != client_secret:
        logger.error(f"[TOKEN] Rejected: Invalid client credentials for '{client_id}'")
        return jsonify({"error": "invalid_client"}), 401
        
    # 2. Validate Authorization Code
    if code not in AUTH_CODES or AUTH_CODES[code] != client_id:
        logger.error(f"[TOKEN] Rejected: Invalid or expired authorization code '{code}' for client '{client_id}'")
        return jsonify({"error": "invalid_grant"}), 400
        
    logger.info(f"[TOKEN] Client and Authorization Code validated successfully.")
    
    # Code is valid, remove it (codes are one-time use)
    del AUTH_CODES[code]
    
    # 3. Generate Access Token (JWT)
    payload = {
        "client_id": client_id,
        "user_id": "user_123", # Mock user
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
    }
    access_token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    
    logger.info(f"[TOKEN] Generated Access Token (JWT). Sending to client...")
    
    return jsonify({
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": 3600
    })

@app.route("/api/user", methods=["GET"])
def get_user():
    logger.info(f"[API] Received request for protected resource /api/user")
    
    # 1. Extract Bearer token from Authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        logger.error(f"[API] Rejected: Missing or malformed Authorization header")
        return jsonify({"error": "missing_token"}), 401
        
    token = auth_header.split(" ")[1]
    
    # 2. Validate token
    try:
        user_info = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        logger.error(f"[API] Rejected: Expired access token")
        return jsonify({"error": "token_expired"}), 401
    except jwt.InvalidTokenError:
        logger.error(f"[API] Rejected: Invalid access token")
        return jsonify({"error": "invalid_token"}), 401
        
    # 3. Return protected resource data
    
    logger.info(f"[API] Token validated for user_id: '{user_info['user_id']}'. Returning user data.")
    
    return jsonify({
        "name": "Jane Doe",
        "email": "jane.doe@example.com",
        "user_id": user_info["user_id"]
    })

if __name__ == "__main__":
    logger.info("Starting Flask OAuth2 Server on port 5001...")
    app.run(port=5001, debug=True)

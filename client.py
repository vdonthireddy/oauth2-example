import streamlit as st
import requests
import urllib.parse
import logging
import sys
import jwt
import json
# Set up detailed logging (force to stdout so it shows in client.log instead of stderr)
logging.basicConfig(filename='app.log', level=logging.INFO, format='%(asctime)s - CLIENT - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
CLIENT_ID = "my-client-id"
CLIENT_SECRET = "my-super-secret"
REDIRECT_URI = "http://localhost:8501/"
AUTHORIZE_URL = "http://localhost:5001/authorize"
TOKEN_URL = "http://localhost:5001/token"
API_URL = "http://localhost:5001/api/user"

st.set_page_config(page_title="OAuth2 Client", page_icon="🔐")

st.title("Simple OAuth2 Client")

# Initialize session state variables
if "access_token" not in st.session_state:
    st.session_state.access_token = None

# Step 1: Check if we have an access token already
if st.session_state.access_token:
    st.success("You are logged in!")
    
    if st.button("Fetch Protected User Data"):
        logger.info(f"[API_CALL] Requesting protected resource at {API_URL}")
        logger.info(f"[API_CALL] Using Access Token: {st.session_state.access_token}")
        
        try:
            decoded_token = jwt.decode(st.session_state.access_token, options={"verify_signature": False})
            logger.info(f"[API_CALL] Decoded Access Token: {json.dumps(decoded_token)}")
        except Exception as e:
            logger.error(f"[API_CALL] Failed to decode token as JWT: {e}")
        
        headers = {"Authorization": f"Bearer {st.session_state.access_token}"}
        response = requests.get(API_URL, headers=headers)
        
        logger.info(f"[API_CALL] Received Status Code: {response.status_code}")
        if response.status_code == 200:
            logger.info(f"[API_CALL] Received Data: {response.json()}")
            st.json(response.json())
        else:
            logger.error(f"[API_CALL] Failed to fetch data: {response.text}")
            st.error(f"Failed to fetch data: {response.text}")
            
    if st.button("Logout"):
        logger.info("[USER_ACTION] User clicked Logout. Clearing access token.\n\n")
        st.session_state.access_token = None
        st.query_params.clear()
        st.rerun()

else:
    # Step 2: Check if we are handling a redirect from the Authorization Server
    query_params = st.query_params
    if "code" in query_params:
        code = query_params["code"]
        st.info(f"Received Authorization Code: {code}")
        logger.info(f"[CALLBACK] Intercepted redirect with Authorization Code: {code}")
        
        # Step 3: Exchange code for Access Token
        payload = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "code": code,
            "redirect_uri": REDIRECT_URI
        }
        
        logger.info(f"[TOKEN_EXCHANGE] Sending POST request to {TOKEN_URL}")
        logger.info(f"[TOKEN_EXCHANGE] Payload: {payload}")
        
        with st.spinner("Exchanging code for token..."):
            response = requests.post(TOKEN_URL, json=payload)
            
            logger.info(f"[TOKEN_EXCHANGE] Received Status Code: {response.status_code}")
            
            if response.status_code == 200:
                token_data = response.json()
                logger.info(f"[TOKEN_EXCHANGE] Success! Received token data: {token_data}")
                
                st.session_state.access_token = token_data["access_token"]
                st.success("Token received successfully!")
                
                # Clear the query params from URL to clean it up
                st.query_params.clear()
                st.rerun()
            else:
                logger.error(f"[TOKEN_EXCHANGE] Failed: {response.text}")
                st.error(f"Token exchange failed: {response.text}")
                
    else:
        # Step 4: Show Login button
        st.write("You are not logged in.")
        
        # Build the authorization URL
        params = {
            "response_type": "code",
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI
        }
        url_params = urllib.parse.urlencode(params)
        auth_url = f"{AUTHORIZE_URL}?{url_params}"
        
        # We use a markdown link styled as a button so it can redirect the user's browser
        st.markdown(
            f'<a href="{auth_url}" target="_self" style="'
            f'display: inline-block; padding: 10px 20px; '
            f'background-color: #4CAF50; color: white; '
            f'text-align: center; text-decoration: none; '
            f'border-radius: 5px;">Login with OAuth2 Server</a>',
            unsafe_allow_html=True
        )

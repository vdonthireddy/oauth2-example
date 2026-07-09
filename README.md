# Simple OAuth2 Implementation from Scratch

This project demonstrates the core concepts of the **OAuth2 Authorization Code Flow** by implementing a custom Authorization Server and Client entirely from scratch. 

We purposely avoided using comprehensive OAuth2 libraries (like `oauthlib` or `Authlib`) to clearly expose the raw HTTP mechanics (redirects, query parameters, token exchange) that make OAuth2 work.

## Project Structure

* **`server.py`**: A lightweight Flask application acting as both the **Authorization Server** (handles login and token generation) and the **Resource Server** (hosts the protected user data).
* **`client.py`**: A Streamlit application acting as the **OAuth2 Client** (a third-party app trying to access the user's data).
* **`test_oauth2.py`**: A suite of automated unit tests to verify the security and logic of the OAuth2 endpoints.
* **`requirements.txt`**: The standard Python dependencies needed to run the apps.

## Prerequisites

- Python 3.7+ installed on your machine.

## Installation

1. It is recommended to create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## How to Run

### Option 1: Automated Start/Stop
You can use the provided bash scripts to start and stop both applications in the background automatically.

**Start the apps:**
```bash
./start.sh
```
*This will start both the server and client. You can view their combined chronological logs in `app.log`.*

**Stop the apps:**
```bash
./stop.sh
```

### Option 2: Manual Run
You can run the server and the client simultaneously in two separate terminal windows.

#### 1. Start the Server
In your first terminal window, start the Flask server:
```bash
python server.py
```
*The server will start running on `http://localhost:5001`*

#### 2. Start the Client
In your second terminal window, start the Streamlit client app:
```bash
streamlit run client.py
```
*The client will automatically open in your browser at `http://localhost:8501`*

## Test the Flow
1. Open the Streamlit Client in your browser.
2. Click the **"Login with OAuth2 Server"** button.
3. You will be redirected to the server, which will instantly generate an authorization code and redirect you back to the client.
4. The client will automatically exchange the code for an Access Token in the background.
5. Click **"Fetch Protected User Data"** to use your new Access Token to retrieve mock data from the server.

## Running Tests

To run the automated test suite and verify the integrity of the OAuth2 server logic:
```bash
python -m unittest test_oauth2.py
```

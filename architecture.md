# OAuth2 Architecture

This document describes the technical architecture of the custom OAuth2 implementation. 
The system is built on two primary components designed to demonstrate the **Authorization Code Flow** using **JSON Web Tokens (JWT)**.

## System Components

### 1. Authorization & Resource Server (`server.py`)
Built using Flask, this component acts as a unified server that handles identity verification, token generation, and hosts the protected resources.

**Endpoints:**
- `GET /authorize`: The authorization endpoint. Validates the `client_id` and `redirect_uri`, then generates a one-time use `authorization_code`. In a production environment, this is where the user login and consent screens would be displayed.
- `POST /token`: The token exchange endpoint. It accepts the `authorization_code`, verifies the `client_secret` (authenticating the client), and issues a signed `access_token` (JWT).
- `GET /api/user`: The resource endpoint. It requires a valid `Authorization: Bearer <jwt-token>` header. It cryptographically verifies the JWT signature and uses the claims to return the user's data.

**State Management (In-Memory):**
- `CLIENTS`: Stores registered clients and their credentials (client_secret, redirect_uri).
- `AUTH_CODES`: A temporary store for issued authorization codes, mapped to the client that requested them. Codes are deleted immediately upon use.
*Note: Access Tokens are no longer stored in memory because the system now uses stateless JSON Web Tokens (JWTs).*

### 2. OAuth2 Client (`client.py`)
Built using Streamlit, this component represents a third-party application attempting to access the user's data on the Resource Server.

**Flow:**
- Checks for an existing `access_token` in the session state.
- If unauthenticated, it constructs a URL and redirects the user to the Server's `/authorize` endpoint.
- It acts as the callback handler, capturing the `code` query parameter upon redirect.
- It makes a server-to-server HTTP POST request to the `/token` endpoint to exchange the code and its `client_secret` for the `access_token`.
- It decodes the JWT locally (without verifying the signature) to extract and log claims.
- It uses the `access_token` to make authenticated GET requests to the protected `/api/user` endpoint.

## Component Architecture Diagram

```mermaid
graph LR
    User["User / Web Browser"]
    
    subgraph Client Application
        Client["Streamlit App (client.py)"]
    end
    
    subgraph OAuth2 Server
        Auth["Flask Server (server.py)"]
        DB[("In-Memory DB")]
    end
    
    User <-->|Interacts| Client
    User <-->|Authorizes| Auth
    Client <-->|Token Exchange| Auth
    Client <-->|API Calls| Auth
    Auth <-->|Reads/Writes| DB
```

## Sequence Diagram (Authorization Code Flow)

```mermaid
sequenceDiagram
    actor User
    participant Browser as Web Browser
    participant Client as Streamlit Client
    participant Server as Flask Server
    
    Note over Client,Browser: Client renders a Markdown hyperlink on the UI
    User->>Browser: Clicks "Login" link
    Browser->>Server: GET /authorize?response_type=code&client_id=...
    Note over Server: Validates client_id and redirect_uri
    Server-->>Browser: (Implicitly) Approves access
    Note over Server: Generates short-lived Authorization Code
    Server-->>Browser: HTTP 302 Redirect to http://localhost:8501/?code=XYZ123
    
    Browser->>Client: Automatically follows redirect: GET /?code=XYZ123
    Note over Client: Parses URL query parameters (st.query_params) to extract "code"
    
    Note over Client: Secure Server-to-Server Call
    Client->>Server: POST /token (code, client_secret)
    Note over Server: Validates code and client_secret
    Note over Server: Generates signed JWT Access Token
    Server-->>Client: Returns JSON {access_token: "eyJhbGciOi...", token_type: "Bearer"}
    
    Note over Client: Fetches Protected Resource
    Client->>Server: GET /api/user (Header: Authorization: Bearer eyJhbGciOi...)
    Note over Server: Verifies JWT signature & expiration
    Server-->>Client: Returns JSON {User Data}
    Client-->>User: Displays Protected Data
```

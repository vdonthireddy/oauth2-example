# OAuth2 Architecture

This document describes the technical architecture of the custom OAuth2 implementation. 
The system is built on two primary components designed to demonstrate the **Authorization Code Flow**.

## System Components

### 1. Authorization & Resource Server (`server.py`)
Built using Flask, this component acts as a unified server that handles identity verification, token generation, and hosts the protected resources.

**Endpoints:**
- `GET /authorize`: The authorization endpoint. Validates the `client_id` and `redirect_uri`, then generates a one-time use `authorization_code`. In a production environment, this is where the user login and consent screens would be displayed.
- `POST /token`: The token exchange endpoint. It accepts the `authorization_code`, verifies the `client_secret` (authenticating the client), and issues an `access_token`.
- `GET /api/user`: The resource endpoint. It requires a valid `Authorization: Bearer <token>` header to return the user's data.

**State Management (In-Memory):**
- `CLIENTS`: Stores registered clients and their credentials (client_secret, redirect_uri).
- `AUTH_CODES`: A temporary store for issued authorization codes, mapped to the client that requested them. Codes are deleted immediately upon use.
- `ACCESS_TOKENS`: Stores generated access tokens, mapping them to the associated user and client.

### 2. OAuth2 Client (`client.py`)
Built using Streamlit, this component represents a third-party application attempting to access the user's data on the Resource Server.

**Flow:**
- Checks for an existing `access_token` in the session state.
- If unauthenticated, it constructs a URL and redirects the user to the Server's `/authorize` endpoint.
- It acts as the callback handler, capturing the `code` query parameter upon redirect.
- It makes a server-to-server HTTP POST request to the `/token` endpoint to exchange the code and its `client_secret` for the `access_token`.
- It uses the `access_token` to make authenticated GET requests to the protected `/api/user` endpoint.

## Sequence Diagram (Authorization Code Flow)

```mermaid
sequenceDiagram
    actor User
    participant Client as Streamlit Client
    participant Server as Flask Server
    
    User->>Client: Clicks "Login"
    Client->>Server: Redirects to /authorize?response_type=code&client_id=...
    Server-->>User: (Implicitly) Approves access
    Server->>Client: Redirects to /?code=XYZ123
    Client->>Server: POST /token (code, client_secret)
    Server-->>Client: Returns JSON {access_token: "ABC987"}
    Client->>Server: GET /api/user (Header: Bearer ABC987)
    Server-->>Client: Returns JSON {User Data}
    Client-->>User: Displays Protected Data
```

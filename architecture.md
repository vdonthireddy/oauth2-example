# OAuth2 Architecture

This document describes the technical architecture of the custom OAuth2 implementation. 
The system is built on two primary components designed to demonstrate the **Authorization Code Flow** using **JSON Web Tokens (JWT)**.

## System Components

### 1. Authorization & Resource Server
This component acts as a unified server that handles identity verification, token generation, and hosts the protected resources.

**Endpoints:**
- `GET /authorize`: The authorization endpoint. Validates the `client_id` and `redirect_uri`, then generates a one-time use `authorization_code`. In a production environment, this is where the user login and consent screens would be displayed.
- `POST /token`: The token exchange endpoint. It accepts the `authorization_code`, verifies the `client_secret` (authenticating the client), and issues a signed `access_token` (JWT).
- `GET /api/user`: The resource endpoint. It requires a valid `Authorization: Bearer <jwt-token>` header. It cryptographically verifies the JWT signature and uses the claims to return the user's data.

**State Management (In-Memory):**
- `CLIENTS`: Stores registered clients and their credentials (client_secret, redirect_uri).
- `AUTH_CODES`: A temporary store for issued authorization codes, mapped to the client that requested them. Codes are deleted immediately upon use.
*Note: Access Tokens are no longer stored in memory because the system now uses stateless JSON Web Tokens (JWTs).*

### 2. OAuth2 Client
This component represents a third-party application attempting to access the user's data on the Resource Server.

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
        Client["Client Application"]
    end
    
    subgraph OAuth2 Server
        Auth["Authorization Server"]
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
    participant Client as Client Application
    participant Server as Auth Server
    
    Note over Client,Browser: Client renders a login hyperlink on the UI
    User->>Browser: Clicks "Login" link
    Browser->>Server: GET /authorize?response_type=code&client_id=...
    Note over Server: Validates client_id and redirect_uri
    Server-->>Browser: (Implicitly) Approves access
    Note over Server: Generates short-lived Authorization Code
    Server-->>Browser: HTTP 302 Redirect to http://localhost:8501/?code=XYZ123
    
    Browser->>Client: Automatically follows redirect: GET /?code=XYZ123
    Note over Client: Parses URL query parameters to extract "code"
    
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

## Security: JWT Tampering

If a malicious client or user intercepts and edits the contents of the JWT token (for example, attempting to escalate privileges by changing their `user_id` to `"admin"`), the server will instantly reject the token.

A JSON Web Token consists of three parts:
1. **Header:** Metadata about the token (e.g., algorithm).
2. **Payload:** The actual data claims (e.g., `client_id`, `user_id`, `exp`).
3. **Signature:** A cryptographic hash created by the server.

Because the Header and Payload are merely Base64 encoded (not encrypted), they can be decoded and edited by anyone. However, the **Signature** prevents tampering. When the server generates the token, it hashes the Header and Payload using a private secret key (`JWT_SECRET`). 

If a client alters the Payload and sends the token to a protected endpoint (like `/api/user`), the server takes the modified Payload and recalculates what the Signature *should* be using its private key. Because the Payload was changed without knowing the private key, the recalculated signature will fail to match the token's attached signature. 

This mismatch triggers an invalid token error (e.g., an Invalid Signature Exception), and the server immediately responds with an HTTP 401 Unauthorized (`{"error": "invalid_token"}`) to block the request.

---

## Alternative Flow: Client Credentials

While this example application currently implements the **Authorization Code Flow** (which is designed for delegating user access), another very common OAuth2 variation is the **Client Credentials Flow**. 

### When to use it
The Client Credentials flow is designed exclusively for **Machine-to-Machine (M2M)** communication. It is used when a backend service (like a microservice, daemon, or cron job) needs to authenticate itself to an API to perform administrative tasks or access its own resources, with **no human user involved**.

### How it works
Because there is no human user to log in or grant consent, there are no browser redirects or authorization codes. The client application securely authenticates directly with the authorization server using its own credentials (`client_id` and `client_secret`) and requests a token with the `grant_type=client_credentials`.

### Sequence Diagram (Client Credentials Flow)

```mermaid
sequenceDiagram
    participant Client as Backend Service (Client)
    participant Server as Auth Server
    
    Note over Client,Server: Machine-to-Machine communication (No User/Browser involved)
    
    Client->>Server: POST /token (grant_type="client_credentials", client_id, client_secret)
    Note over Server: Validates client_id and client_secret
    Note over Server: Generates signed JWT Access Token
    Server-->>Client: Returns JSON {access_token: "eyJhbGciOi...", token_type: "Bearer"}
    
    Note over Client: Fetches Protected Resource
    Client->>Server: GET /api/service-data (Header: Authorization: Bearer eyJhbGciOi...)
    Note over Server: Verifies JWT signature & permissions
    Server-->>Client: Returns JSON {Protected Data}
```

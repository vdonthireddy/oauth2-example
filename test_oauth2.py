import unittest
import json
from server import app, CLIENTS, AUTH_CODES, ACCESS_TOKENS

class TestOAuth2Server(unittest.TestCase):
    
    def setUp(self):
        # Setup Flask test client
        self.app = app.test_client()
        self.app.testing = True
        
        # Reset in-memory stores before each test
        AUTH_CODES.clear()
        ACCESS_TOKENS.clear()
        
        # Setup test data
        self.client_id = "test-client"
        self.client_secret = "test-secret"
        self.redirect_uri = "http://localhost:8501/"
        
        CLIENTS[self.client_id] = {
            "client_secret": self.client_secret,
            "redirect_uri": self.redirect_uri
        }

    def tearDown(self):
        # Clean up test client
        if self.client_id in CLIENTS:
            del CLIENTS[self.client_id]

    def test_1_authorize_endpoint(self):
        """Test the /authorize endpoint returns a redirect with a code."""
        response = self.app.get(
            f"/authorize?client_id={self.client_id}&redirect_uri={self.redirect_uri}"
        )
        
        # Verify it redirects
        self.assertEqual(response.status_code, 302)
        location = response.headers.get("Location")
        
        # Verify redirect contains a code
        self.assertTrue(location.startswith(self.redirect_uri))
        self.assertIn("?code=", location)
        
        # Extract the code
        code = location.split("?code=")[1]
        
        # Verify code was stored properly in the server
        self.assertIn(code, AUTH_CODES)
        self.assertEqual(AUTH_CODES[code], self.client_id)

    def test_2_token_exchange(self):
        """Test exchanging a valid code for an access token."""
        # 1. Manually add a valid code to the server's storage
        test_code = "valid-test-code"
        AUTH_CODES[test_code] = self.client_id
        
        # 2. Call the /token endpoint
        payload = {
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": test_code,
            "redirect_uri": self.redirect_uri
        }
        
        response = self.app.post("/token", json=payload)
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("access_token", data)
        self.assertEqual(data["token_type"], "Bearer")
        
        # Verify code is consumed/deleted
        self.assertNotIn(test_code, AUTH_CODES)
        
        # Verify token is stored properly in the server
        access_token = data["access_token"]
        self.assertIn(access_token, ACCESS_TOKENS)

    def test_3_invalid_token_exchange(self):
        """Test token endpoint rejects invalid codes or credentials."""
        # Invalid client secret
        test_code = "valid-test-code"
        AUTH_CODES[test_code] = self.client_id
        payload = {
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "client_secret": "wrong-secret",
            "code": test_code,
            "redirect_uri": self.redirect_uri
        }
        response = self.app.post("/token", json=payload)
        self.assertEqual(response.status_code, 401)
        
        # Invalid code
        payload["client_secret"] = self.client_secret
        payload["code"] = "wrong-code"
        response = self.app.post("/token", json=payload)
        self.assertEqual(response.status_code, 400)

    def test_4_protected_resource(self):
        """Test accessing the protected /api/user resource."""
        # 1. Manually add a valid access token
        test_token = "valid-test-token"
        ACCESS_TOKENS[test_token] = {
            "client_id": self.client_id,
            "user_id": "test_user_123"
        }
        
        # 2. Test without token
        response_no_token = self.app.get("/api/user")
        self.assertEqual(response_no_token.status_code, 401)
        
        # 3. Test with valid token
        headers = {"Authorization": f"Bearer {test_token}"}
        response_valid = self.app.get("/api/user", headers=headers)
        self.assertEqual(response_valid.status_code, 200)
        
        data = json.loads(response_valid.data)
        self.assertEqual(data["user_id"], "test_user_123")

if __name__ == '__main__':
    unittest.main()

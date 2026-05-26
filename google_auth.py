import os
import requests
import urllib.parse

def get_google_auth_url(GOOGLE_CLIENT_ID, GOOGLE_REDIRECT_URI):

    query_params = {
        "client_id":     os.environ.get("GOOGLE_CLIENT_ID"),
        "redirect_uri":  os.environ.get("GOOGLE_REDIRECT_URI"),
        "response_type": "code",
        "scope": " ".join([
            "openid",
            "email",
            "profile",
        ]),
        "access_type": "offline",
    }
 
    query_string = urllib.parse.urlencode(query_params, quote_via=urllib.parse.quote)
    base_url = "https://accounts.google.com/o/oauth2/v2/auth"
    return f"{base_url}?{query_string}"
 
def exchange_code_for_token(code):

    response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code":          code,
            "client_id":     os.environ.get("GOOGLE_CLIENT_ID"),
            "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET"),
            "redirect_uri":  os.environ.get("GOOGLE_REDIRECT_URI"),
            "grant_type":    "authorization_code",
        },
        timeout=10,
    )
 
    if response.status_code != 200:
        print(f"Token exchange error: {response.text}")
        return None
 
    return response.json()

def get_user_info(access_token):

    response = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
 
    if response.status_code != 200:
        print(f"Userinfo error: {response.text}")
        return None
 
    return response.json()
 

def handle_callback(code):
    
    token_data = exchange_code_for_token(code)
    if not token_data:
        return None
 
    access_token = token_data.get("access_token")
    if not access_token:
        return None
 

    user_info = get_user_info(access_token)
    if not user_info:
        return None
 
    return {
        "google_id": user_info.get("id"),
        "email":     user_info.get("email"),
        "name":      user_info.get("name"),
    }
  
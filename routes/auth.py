from flask import Blueprint, request, jsonify
from supabase import create_client
from config import SUPABASE_URL, SUPABASE_KEY
from utils.helpers import hash_password, check_password, generate_jwt
from utils.email import send_verification_email
import uuid

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/signup", methods=["POST"])
def signup():
    data = request.json
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    hashed = hash_password(password)
    user_id = str(uuid.uuid4())

    # Check if user already exists
    existing = supabase.table("users").select("*").eq("email", email).execute()
    if existing.data:
        user = existing.data[0]
        if not user["is_verified"]:
            verification_link = f"http://localhost:5000/api/auth/verify/{user['id']}"
            send_verification_email(email, verification_link)
            return jsonify({"message": "Email exists but not verified. Verification resent!"})
        return jsonify({"error": "Email already registered"}), 400

    # Insert user
    supabase.table("users").insert({
        "id": user_id,
        "full_name": username,
        "email": email,
        "password_hash": hashed,
        "is_verified": False
    }).execute()

    # Send verification email
    verification_link = f"http://localhost:5000/api/auth/verify/{user_id}"
    send_verification_email(email, verification_link)

    return jsonify({"message": "Signup successful! Verify your email."})


@auth_bp.route("/verify/<user_id>")
def verify_email(user_id):
    supabase.table("users").update({"is_verified": True}).eq("id", user_id).execute()
    return "<h3>Email verified! You can now <a href='/login.html'>login</a></h3>"


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")

    res = supabase.table("users").select("*").eq("email", email).execute()
    user = res.data[0] if res.data else None

    if not user:
        return jsonify({"error": "User not found"}), 404
    if not user["is_verified"]:
        return jsonify({"error": "Email not verified"}), 403
    if not check_password(password, user["password_hash"]):
        return jsonify({"error": "Wrong password"}), 403

    token = generate_jwt(user["id"])
    return jsonify({"token": token, "user": {"username": user["full_name"], "email": user["email"]}})

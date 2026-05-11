from flask import Blueprint, request, jsonify
from supabase import create_client
from config import SUPABASE_URL, SUPABASE_KEY, PAYSTACK_SECRET_KEY, PAYSTACK_CALLBACK_URL
from utils.helpers import decode_jwt
import requests

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
orders_bp = Blueprint("orders", __name__)

# -------------------------------
# 1️⃣ Create order in Supabase (after payment)
# -------------------------------
@orders_bp.route("/orders", methods=["POST"])
def create_order():
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user_data = decode_jwt(token)
    if not user_data:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.json
    products = data.get("products")  # array of {name, price, quantity, image}
    delivery_address = data.get("delivery_address", "")
    total = sum(p["price"] * p["quantity"] for p in products)
    status = data.get("status", "pending")  # pending or paid

    supabase.table("orders").insert({
        "user_id": user_data["user_id"],
        "products": products,
        "total_amount": total,
        "status": status,
        "delivery_address": delivery_address
    }).execute()

    return jsonify({"message": "Order created"}), 201


# -------------------------------
# 2️⃣ Initialize Paystack payment
# -------------------------------
@orders_bp.route("/initialize_payment", methods=["POST"])
def initialize_payment():
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user_data = decode_jwt(token)
    if not user_data:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    total = int(data['total'] * 100)  # convert to kobo
    delivery_address = data.get("delivery_address", "")
    cart = data.get('cart', [])

    # Use registered user email from Supabase instead of form
    user_email = user_data.get("email")

    headers = {
        "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "email": user_email,
        "amount": total,
        "callback_url": PAYSTACK_CALLBACK_URL,
        "metadata": {
            "cart": cart,
            "delivery_address": delivery_address
        }
    }

    response = requests.post("https://api.paystack.co/transaction/initialize", json=payload, headers=headers)
    res_data = response.json()

    if res_data.get('status'):
        return jsonify({
            "status": "success",
            "authorization_url": res_data['data']['authorization_url']
        })
    else:
        return jsonify({"status": "error", "message": res_data.get('message', 'Payment initialization failed')}), 400


# -------------------------------
# 3️⃣ Verify Paystack payment (optional but recommended)
# -------------------------------
@orders_bp.route("/verify_payment/<reference>", methods=["GET"])
def verify_payment(reference):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user_data = decode_jwt(token)
    if not user_data:
        return jsonify({"error": "Unauthorized"}), 401

    headers = {
        "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}"
    }
    response = requests.get(f"https://api.paystack.co/transaction/verify/{reference}", headers=headers)
    res_data = response.json()

    if res_data.get("status") and res_data["data"]["status"] == "success":
        # Save order as paid
        cart = res_data["data"]["metadata"].get("cart", [])
        delivery_address = res_data["data"]["metadata"].get("delivery_address", "")
        total = res_data["data"]["amount"] / 100

        supabase.table("orders").insert({
            "user_id": user_data["user_id"],
            "products": cart,
            "total_amount": total,
            "status": "paid",
            "delivery_address": delivery_address,
            "payment_reference": reference
        }).execute()

        return jsonify({"status": "success", "message": "Payment verified", "data": res_data["data"]})
    else:
        return jsonify({"status": "error", "message": "Payment verification failed"}), 400

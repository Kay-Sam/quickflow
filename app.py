from flask import Flask, request, jsonify,render_template,redirect
from flask_cors import CORS
from supabase import create_client, Client
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
import os
import re
import time
import bcrypt
import uuid
import jwt
import datetime

SECRET = os.getenv("SECRET")

load_dotenv()

app = Flask(__name__)
CORS(app)

# =====================
# SUPABASE
# =====================
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# =====================
# ADMIN AUTH (SIMPLE BUT OK FOR MVP)
# =====================
def verify_admin(req):
    token = req.headers.get("Authorization")

    if not token:
        return False

    token = token.replace("Bearer ", "")

    try:
        decoded = jwt.decode(token, SECRET, algorithms=["HS256"])
        return decoded.get("is_admin") == True
    except:
        return False


# =====================
# UTIL: SLUG GENERATOR
# =====================

def generate_slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

@app.route("/admin/login")
def admin_login_page():
    return render_template("admin/admin-login.html")

@app.route("/admin/dashboard")
def admin_dashboard():
    return render_template("admin/dashboard.html")

@app.route("/admin/products")
def admin_products():
    return render_template("admin/products.html")
  

@app.route("/admin/product-form")
def product_form():
    return render_template("admin/product-form.html")
# =====================
# HEALTH
# =====================
@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Quickflow API running"})


@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.json
    username = data.get("username")
    password = data.get("password")

    # 1. get user from supabase
    res = supabase.table("users").select("*").eq("username", username).single().execute()

    if not res.data:
        return jsonify({"error": "Invalid credentials"}), 401

    user = res.data

    # 2. check password using bcrypt
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return jsonify({"error": "Invalid credentials"}), 401

    # 3. check admin
    if not user.get("is_admin"):
        return jsonify({"error": "Not admin"}), 403

    # 4. create JWT
    token = jwt.encode({
        "user_id": user["id"],
        "is_admin": True,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=2)
    }, SECRET, algorithm="HS256")

    return jsonify({
        "token": token
    })
# =====================
# GET PRODUCTS
# =====================
@app.route("/api/products", methods=["GET"])
def get_products():
    try:
        res = supabase.table("products").select("*").order("created_at", desc=True).execute()
        return jsonify(res.data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =====================
# GET SINGLE PRODUCT
# =====================
@app.route("/api/products/<slug>", methods=["GET"])
def get_product(slug):
    try:
        res = supabase.table("products").select("*").eq("slug", slug).single().execute()
        return jsonify(res.data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =====================
# CREATE PRODUCT (ADMIN)
# =====================
@app.route("/api/admin/products", methods=["POST"])
def create_product():

    if not verify_admin(request):
        return jsonify({"error": "Unauthorized"}), 401

    try:

        name = request.form.get("name")
        category = request.form.get("category")

        slug = generate_slug(name) + "-" + str(int(time.time()))

        image_url = ""

        # =====================
        # IMAGE UPLOAD
        # =====================
        image = request.files.get("image")

        if image:

            filename = secure_filename(image.filename)

            folder = "others"

            if category == "brand-new-generators":
                folder = "generators"

            elif category == "spare-parts":
                folder = "spare-parts"

            elif category == "gas-generators":
                folder = "gas-generators"

            elif category == "fairly-used-generators":
                folder = "fairly-used"

            file_path = f"{folder}/{filename}"

            file_bytes = image.read()

            supabase.storage.from_("products").upload(
                file_path,
                file_bytes,
                {
                    "content-type": image.content_type
                }
            )

            image_url = (
                f"{SUPABASE_URL}"
                f"/storage/v1/object/public/products/"
                f"{file_path}"
            )

        # =====================
        # DATABASE INSERT
        # =====================
        new_product = {

            "name": name,

            "slug": slug,

            "category": category,

            "price": request.form.get("price"),

            "description": request.form.get("description"),

            "featured":
                request.form.get("featured") == "true",

            "in_stock":
                request.form.get("in_stock") == "true",

            "image_url": image_url
        }

        res = (
            supabase
            .table("products")
            .insert(new_product)
            .execute()
        )

        return jsonify({
            "message": "Product created",
            "data": res.data
        }), 201

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@app.route("/api/admin/products/<product_id>", methods=["GET"])
def get_product_by_id(product_id):

    try:
        res = supabase.table("products").select("*").eq("id", product_id).single().execute()
        return jsonify(res.data), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# =====================
# UPDATE PRODUCT
# =====================
@app.route("/api/admin/products/<product_id>", methods=["PUT"])
def update_product(product_id):

    if not verify_admin(request):
        return jsonify({"error": "Unauthorized"}), 401

    try:
        name = request.form.get("name")
        category = request.form.get("category")

        update_data = {
            "name": name,
            "category": category,
            "price": request.form.get("price"),
            "description": request.form.get("description"),
            "featured": request.form.get("featured") == "true",
            "in_stock": request.form.get("in_stock") == "true",
        }

        # IMAGE UPDATE (IMPORTANT FIX)
        image = request.files.get("image")

        if image:
            filename = secure_filename(image.filename)
            file_path = f"{category}/{filename}"

            supabase.storage.from_("products").upload(
                file_path,
                image.read(),
                {"content-type": image.content_type}
            )

            update_data["image_url"] = (
                f"{SUPABASE_URL}/storage/v1/object/public/products/{file_path}"
            )

        res = (
            supabase.table("products")
            .update(update_data)
            .eq("id", product_id)
            .execute()
        )

        return jsonify(res.data), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# =====================
# DELETE PRODUCT
# =====================
@app.route("/api/admin/products/<product_id>", methods=["DELETE"])
def delete_product(product_id):

    if not verify_admin(request):
        return jsonify({"error": "Unauthorized"}), 401

    try:
        supabase.table("products").delete().eq("id", product_id).execute()
        return jsonify({"message": "Deleted"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =====================
# WHATSAPP ORDER
# =====================
@app.route("/api/whatsapp-order", methods=["POST"])
def whatsapp_order():

    data = request.json

    name = data.get("name")
    phone = data.get("phone")
    items = data.get("items", [])

    msg = f"Hello Quickflow%0AName: {name}%0APhone: {phone}%0A%0AOrders:%0A"

    for i in items:
        msg += f"- {i['name']} x {i['quantity']}%0A"

    return jsonify({"message": msg})


# =====================
# TEST
# =====================
@app.route("/api/test")
def test():
    return jsonify({"status": "ok"})

# =====================
# TEST SUPABASE
# =====================
@app.route("/api/test-supabase", methods=["GET"])
def test_supabase():

    try:

        data = (
            supabase
            .table("products")
            .select("*")
            .limit(1)
            .execute()
        )

        return jsonify({
            "status": "connected",
            "data": data.data
        })

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        })

if __name__ == "__main__":
    app.run(debug=True)
from flask import Blueprint, jsonify
from supabase import create_client
from config import SUPABASE_URL, SUPABASE_KEY

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
products_bp = Blueprint("products", __name__)

@products_bp.route("/products")
def get_products():
    res = supabase.table("products").select("*").execute()
    return jsonify(res.data)

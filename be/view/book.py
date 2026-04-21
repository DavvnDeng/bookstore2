from flask import Blueprint, request, jsonify
from be.model.book_search import BookSearch

bp_book = Blueprint("book", __name__, url_prefix="/book")


@bp_book.route("/search", methods=["POST"])
def search():
    body = request.get_json(force=True, silent=True) or {}
    keyword: str = body.get("keyword") or body.get("q")
    fields = body.get("fields") or []  # ["title","tags","content","book_intro","toc"]
    store_id = body.get("store_id")
    page = body.get("page", 1)
    page_size = body.get("page_size", 20)

    s = BookSearch()
    code, message, data = s.search(keyword, fields, store_id, page, page_size)
    return jsonify({"message": message, **data}), code

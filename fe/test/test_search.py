import uuid
import requests
import pytest

from fe.access.new_seller import register_new_seller
from fe.access.book import Book
from fe import conf


def _make_book_with(text: str) -> Book:
    b = Book()
    b.id = f"search_book_{uuid.uuid4()}"
    b.title = f"{text} 的书名"
    b.author = "tester"
    b.publisher = "demo"
    b.original_title = "orig"
    b.translator = "trans"
    b.pub_year = "2025"
    b.pages = 10
    b.price = 123
    b.currency_unit = "CNY"
    b.binding = "paper"
    b.isbn = str(uuid.uuid4())
    b.author_intro = "作者介绍 " + text
    b.book_intro = "简介包含关键字: " + text
    b.content = "目录/内容 包含 " + text
    b.tags = ["测试", text]
    b.pictures = []
    return b


class TestBookSearch:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.seller_id = f"seller_{uuid.uuid4()}"
        self.store_id = f"store_{uuid.uuid4()}"
        self.password = "pwd"
        self.keyword = "独特关键词XYZ"

        self.seller = register_new_seller(self.seller_id, self.password)
        assert self.seller.create_store(self.store_id) == 200

        book = _make_book_with(self.keyword)
        assert self.seller.add_book(self.store_id, 5, book) == 200
        yield

    def test_search_global(self):
        url = conf.URL.rstrip('/') + '/book/search'
        r = requests.post(url, json={
            "keyword": self.keyword,
            "fields": ["title", "tags", "content", "book_intro"],
            "page": 1,
            "page_size": 10
        })
        assert r.status_code == 200
        data = r.json()
        assert data.get("total", 0) >= 1
        assert any(self.keyword in (item.get("title") or "") or self.keyword in " ".join(item.get("tags") or []) for item in data.get("items", []))

    def test_search_in_store(self):
        url = conf.URL.rstrip('/') + '/book/search'
        r = requests.post(url, json={
            "q": self.keyword,
            "fields": ["toc"],
            "store_id": self.store_id,
            "page": 1,
            "page_size": 5
        })
        assert r.status_code == 200
        data = r.json()
        assert data.get("total", 0) >= 1
        # 只要返回结果数量不为0即可，通过分页参数限制数量
        assert 0 < len(data.get("items", [])) <= 5

from fe import conf
from fe.access import seller, auth


def register_new_seller(user_id, password) -> seller.Seller:
    a = auth.Auth(conf.URL)
    code = a.register(user_id, password)
    if code not in (200, 512):
        assert False, f"register seller failed with code {code}"
    s = seller.Seller(conf.URL, user_id, password)
    return s

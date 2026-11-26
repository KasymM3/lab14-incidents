import json
import random
import time
import urllib.error
import urllib.request


SHOP = "http://shop:8000"
WORDS = ["laptop", "phone", "kazakh", "book", "chair", "lamp", "bag", "shoes", "tea", "pen"]
CARDS = ["visa"] * 6 + ["mastercard"] * 3 + ["unionpay"]


def call(method, path, body=None):
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(
        SHOP + path, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            response.read()
    except (urllib.error.HTTPError, OSError):
        pass


while True:
    if random.random() < 0.7:
        word_count = 6 if random.random() < 0.08 else random.randint(1, 2)
        call("GET", "/api/search?q=" + "+".join(random.choices(WORDS, k=word_count)))
    else:
        call("POST", "/api/checkout", {
            "card": random.choice(CARDS),
            "amount": random.randint(500, 90000),
            "card_number": "".join(random.choices("0123456789", k=16)),
        })
    time.sleep(random.uniform(0.05, 0.25))

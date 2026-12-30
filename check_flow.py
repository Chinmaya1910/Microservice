"""Sends one product through both running services. Start them first: docker compose up --build -d"""
import json
import time
import urllib.error
import urllib.request

DJANGO = 'http://localhost:8000/api/products/'
FLASK = 'http://localhost:8001/api/products/'


def call(method, url, body=None):
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(url, data, {'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            text = response.read()
            return response.status, json.loads(text) if text else None
    except urllib.error.HTTPError as error:
        return error.code, None


def wait_until(step, check, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if check():
                print('ok ', step)
                return
        except OSError:  # not started yet
            pass
        time.sleep(0.2)
    raise SystemExit(f'FAILED after {seconds} s: {step}')


def flask_title(product_id):
    return next((p['title'] for p in call('GET', FLASK)[1] if p['id'] == product_id), None)


wait_until('both services answer', lambda: call('GET', DJANGO)[0] == call('GET', FLASK)[0] == 200)

status, product = call('POST', DJANGO, {'title': 'Racket', 'image': 'racket.png'})
assert status == 201, status
one = f'{DJANGO}{product["id"]}/'
like = f'{FLASK}{product["id"]}/like/'
wait_until('a new product reaches Flask', lambda: flask_title(product['id']) == 'Racket')

assert call('POST', like)[0] == 200
wait_until('a like reaches Django', lambda: call('GET', one)[1]['likes'] == 1)

assert call('POST', like)[0] == 400
print('ok  a second like is refused')

assert call('PUT', one, {'title': 'Blue racket', 'image': 'racket.png'})[0] == 202
wait_until('a new title reaches Flask', lambda: flask_title(product['id']) == 'Blue racket')
assert call('GET', one)[1]['likes'] == 1

assert call('DELETE', one)[0] == 204
wait_until('a deleted product disappears from Flask', lambda: flask_title(product['id']) is None)

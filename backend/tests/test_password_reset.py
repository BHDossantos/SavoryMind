"""Forgotten-password flow: a returning user can get back in by email."""
import re
import time
from unittest.mock import patch

REQ = '/api/account/password-reset/request'
CONFIRM = '/api/account/password-reset/confirm'


def _register(client, email='owner@example.com', password='oldpass1'):
    r = client.post('/api/auth/register', json={
        'email': email, 'password': password, 'display_name': 'Trattoria', 'account_type': 'restaurant'})
    assert r.status_code in (200, 201), r.text
    return r.json()['user']


def _token_from(send):
    html = send.call_args.kwargs['html']
    match = re.search(r'/login#reset=([A-Za-z0-9_\-\.]+)', html)
    assert match, html
    return match.group(1)


def _request(client, email, configured=True):
    with patch('app.api.routes.account.resend_client.is_configured', return_value=configured), \
         patch('app.api.routes.account.resend_client.send_email', return_value=True) as send:
        r = client.post(REQ, json={'email': email})
    return r, send


def test_reset_changes_password_and_link_is_single_use(client):
    _register(client)
    r, send = _request(client, 'Owner@Example.com ')
    assert r.status_code == 200
    assert send.call_count == 1 and send.call_args.kwargs['to'] == 'owner@example.com'
    token = _token_from(send)

    r = client.post(CONFIRM, json={'token': token, 'password': 'newpass1'})
    assert r.status_code == 200, r.text
    assert client.post('/api/auth/login', json={'email': 'owner@example.com', 'password': 'newpass1'}).status_code == 200
    assert client.post('/api/auth/login', json={'email': 'owner@example.com', 'password': 'oldpass1'}).status_code == 401

    # Same link again: the password hash changed, so the token no longer matches.
    again = client.post(CONFIRM, json={'token': token, 'password': 'another1'})
    assert again.status_code == 400
    assert client.post('/api/auth/login', json={'email': 'owner@example.com', 'password': 'newpass1'}).status_code == 200


def test_unknown_email_gets_the_same_answer_and_no_mail(client):
    _register(client)
    known, _ = _request(client, 'owner@example.com')
    unknown, send = _request(client, 'nobody@example.com')
    assert unknown.status_code == known.status_code == 200
    assert unknown.json() == known.json()
    assert send.call_count == 0


def test_without_email_service_says_so_instead_of_promising_a_mail(client):
    _register(client)
    r, send = _request(client, 'owner@example.com', configured=False)
    assert r.status_code == 503
    assert 'hello@savorymind.net' in r.json()['detail']
    assert send.call_count == 0


def test_tampered_or_expired_tokens_are_refused(client, db_session):
    from app.api.routes.account import make_password_reset_token
    from app.models.user import User
    _register(client)
    _, send = _request(client, 'owner@example.com')
    token = _token_from(send)
    payload, sig = token.split('.')
    assert client.post(CONFIRM, json={'token': payload + '.' + sig[:-2] + 'AA', 'password': 'newpass1'}).status_code == 400
    assert client.post(CONFIRM, json={'token': 'x' * 40, 'password': 'newpass1'}).status_code == 400

    user = db_session.query(User).filter_by(email='owner@example.com').one()
    old = make_password_reset_token(user, now=time.time() - 2 * 3600)
    assert client.post(CONFIRM, json={'token': old, 'password': 'newpass1'}).status_code == 400
    assert client.post('/api/auth/login', json={'email': 'owner@example.com', 'password': 'oldpass1'}).status_code == 200


def test_short_new_password_is_rejected(client):
    _register(client)
    _, send = _request(client, 'owner@example.com')
    r = client.post(CONFIRM, json={'token': _token_from(send), 'password': '123'})
    assert r.status_code == 422


def test_email_is_in_the_account_language(client, db_session):
    from app.models.user import User
    _register(client)
    user = db_session.query(User).filter_by(email='owner@example.com').one()
    user.language = 'it'
    db_session.commit()
    _, send = _request(client, 'owner@example.com')
    assert send.call_args.kwargs['subject'] == 'Reimposta la password di SavoryMind'

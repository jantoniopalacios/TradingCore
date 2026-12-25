"""Transporte SMTP simulado: no conecta con Gmail ni envia mensajes reales."""
import smtplib

import pytest

from trading_engine.utils import utils_mail


@pytest.mark.parametrize('mode, expected', [
    ('accepted', True),
    ('partial', False),
    ('auth_failed', False),
    ('timeout', False),
    ('quit_failed', True),
])
def test_smtp_confirmation(monkeypatch, mode, expected):
    calls = []

    class FakeSMTP:
        def __init__(self, host, port, *, timeout):
            assert host == 'smtp.gmail.com' and port == 587
            assert 0 < timeout <= 30
            calls.append('connect')
            if mode == 'timeout':
                raise TimeoutError()

        def starttls(self, *, context):
            assert context.check_hostname
            calls.append('tls')

        def login(self, username, password):
            assert username == 'sender@example.invalid'
            assert password == 'test-only'
            calls.append('login')
            if mode == 'auth_failed':
                raise smtplib.SMTPAuthenticationError(535, b'rejected')

        def sendmail(self, sender, recipients, message):
            assert recipients == ['one@example.invalid', 'two@example.invalid']
            calls.append('send')
            return {'two@example.invalid': (550, b'rejected')} if mode == 'partial' else {}

        def quit(self):
            calls.append('quit')
            if mode == 'quit_failed':
                raise smtplib.SMTPServerDisconnected()

        def close(self):
            calls.append('close')

    monkeypatch.setenv('GMAIL_USER', 'sender@example.invalid')
    monkeypatch.setenv('GMAIL_PASS', 'test-only')
    monkeypatch.setattr(utils_mail.smtplib, 'SMTP', FakeSMTP)
    result = utils_mail.send_email('test', 'body', 'one@example.invalid, two@example.invalid')
    assert result is expected
    assert calls.count('send') == (0 if mode in ('auth_failed', 'timeout') else 1)
    if mode == 'quit_failed':
        assert 'close' in calls


@pytest.mark.parametrize('credentials, recipient', [
    (False, 'one@example.invalid'),
    (True, ''),
    (True, []),
    (True, None),
])
def test_invalid_mail_config_does_not_connect(monkeypatch, credentials, recipient):
    for name in ('GMAIL_USER', 'GMAIL_PASS'):
        if credentials:
            monkeypatch.setenv(name, 'test-only')
        else:
            monkeypatch.delenv(name, raising=False)

    def unexpected_connection(*args, **kwargs):
        pytest.fail('SMTP must not be called for invalid configuration')
    monkeypatch.setattr(utils_mail.smtplib, 'SMTP', unexpected_connection)
    assert utils_mail.send_email('test', 'body', recipient) is False

"""Derive the stored (public) form of a gotify application token from its private form.

gotify v3.1.1 (auth/token.go): private form "gtfy<ident>.<base64url(seed)>",
stored form "gtfy<ident>.<base64url(ed25519 public key of seed)>".
Ed25519 public key derivation follows RFC 8032, section 5.1.5.
"""
import base64
import hashlib

_p = 2 ** 255 - 19
_d = -121665 * pow(121666, _p - 2, _p) % _p
_Gy = 4 * pow(5, _p - 2, _p) % _p


def _recover_x(y, sign):
    x2 = (y * y - 1) * pow(_d * y * y + 1, _p - 2, _p)
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p != 0:
        x = x * pow(2, (_p - 1) // 4, _p) % _p
    if x & 1 != sign:
        x = _p - x
    return x


_G = (_recover_x(_Gy, 0), _Gy, 1, _recover_x(_Gy, 0) * _Gy % _p)


def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % _p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C = 2 * P[3] * Q[3] * _d % _p
    D = 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _p, G * H % _p, F * G % _p, E * H % _p)


def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _encode(P):
    zinv = pow(P[2], _p - 2, _p)
    x = P[0] * zinv % _p
    y = P[1] * zinv % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def public_key(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return _encode(_mul(a, _G))


def _b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _b64e(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def token_forms(private_token):
    """All strings that identify the token: private form, stored form, and their key parts."""
    forms = {private_token}
    if private_token.startswith("gtfy") and private_token.count(".") == 1:
        ident, seed_b64 = private_token[4:].split(".", 1)
        seed = _b64d(seed_b64)
        if len(seed) == 32:
            pub = _b64e(public_key(seed))
            forms.update({seed_b64, pub, "gtfy%s.%s" % (ident, pub)})
    return forms

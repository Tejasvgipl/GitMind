import base64
import ctypes
from ctypes import wintypes

from fastapi import HTTPException

_TOKEN_PREFIX = "dpapi:"


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


crypt32 = ctypes.windll.crypt32
kernel32 = ctypes.windll.kernel32


def _blob_from_bytes(value: bytes):
    raw_buffer = ctypes.create_string_buffer(value)
    blob = DATA_BLOB(len(value), ctypes.cast(raw_buffer, ctypes.POINTER(ctypes.c_byte)))
    return blob, raw_buffer


def _bytes_from_blob(blob: DATA_BLOB):
    if not blob.cbData:
        return b""
    return ctypes.string_at(blob.pbData, blob.cbData)


def _protect_bytes(value: bytes):
    data_in, data_buffer = _blob_from_bytes(value)
    data_out = DATA_BLOB()
    if not crypt32.CryptProtectData(
        ctypes.byref(data_in),
        "GitMind GitHub Token",
        None,
        None,
        None,
        0,
        ctypes.byref(data_out),
    ):
        raise HTTPException(status_code=500, detail="Failed to securely store GitHub access token.")

    try:
        return _bytes_from_blob(data_out)
    finally:
        if data_out.pbData:
            kernel32.LocalFree(data_out.pbData)


def _unprotect_bytes(value: bytes):
    data_in, data_buffer = _blob_from_bytes(value)
    data_out = DATA_BLOB()
    if not crypt32.CryptUnprotectData(
        ctypes.byref(data_in),
        None,
        None,
        None,
        None,
        0,
        ctypes.byref(data_out),
    ):
        raise HTTPException(status_code=500, detail="Failed to read stored GitHub access token.")

    try:
        return _bytes_from_blob(data_out)
    finally:
        if data_out.pbData:
            kernel32.LocalFree(data_out.pbData)


def encrypt_github_token(token: str):
    if not token:
        return None
    protected = _protect_bytes(token.encode("utf-8"))
    return f"{_TOKEN_PREFIX}{base64.b64encode(protected).decode('ascii')}"


def decrypt_github_token(token_value: str):
    if not token_value:
        return None
    if not token_value.startswith(_TOKEN_PREFIX):
        return token_value

    encoded = token_value[len(_TOKEN_PREFIX) :]
    protected = base64.b64decode(encoded.encode("ascii"))
    return _unprotect_bytes(protected).decode("utf-8")

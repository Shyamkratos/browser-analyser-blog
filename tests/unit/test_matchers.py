"""Unit tests for matchers."""

import pytest
from src.utils.validators import is_chrome_extension_id, normalize_chrome_id


def test_is_chrome_extension_id():
    assert is_chrome_extension_id("a" * 32) is True
    assert is_chrome_extension_id("fcoongackakfdmiincikmjgkedcgjkdp") is True
    assert is_chrome_extension_id("") is False
    assert is_chrome_extension_id("abc") is False
    assert is_chrome_extension_id("A" * 32) is False  # uppercase
    assert is_chrome_extension_id("g" * 32) is True  # a-z allowed


def test_normalize_chrome_id():
    assert normalize_chrome_id("  ABCDEF0123456789abcdef0123456789  ") == "abcdef0123456789abcdef0123456789"
    assert normalize_chrome_id("") is None
    assert normalize_chrome_id("x" * 31) is None

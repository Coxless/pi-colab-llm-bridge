"""Small text utilities (contains bugs on purpose)."""


def word_count(text):
    """Number of whitespace-separated words."""
    return len(text.split())


def capitalize_words(text):
    """'hello world' -> 'Hello World'."""
    return " ".join(w.capitalize() for w in text.split())


def is_palindrome(text):
    """True if text reads the same backwards, ignoring case and spaces."""
    s = text.lower().replace(" ", "")
    return s == s[::-1]

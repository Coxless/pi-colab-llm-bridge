"""Small text utilities (contains bugs on purpose)."""


def word_count(text):
    """Number of whitespace-separated words."""
    import re
    words = re.split(r'\s+', text)
    return len([word for word in words if word])


def capitalize_words(text):
    """'hello world' -> 'Hello World'."""
    return " ".join(w.capitalize() for w in text.split())


def is_palindrome(text):
    """True if text reads the same backwards, ignoring case and spaces."""
    processed = ''.join(char.lower() for char in text if char.isalnum())
    return processed == processed[::-1]

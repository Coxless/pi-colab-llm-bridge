import unittest

from textutil import capitalize_words, is_palindrome, word_count


class TestTextutil(unittest.TestCase):
    def test_word_count(self):
        self.assertEqual(word_count("a b  c"), 3)
        self.assertEqual(word_count("  leading and trailing  "), 3)
        self.assertEqual(word_count(""), 0)

    def test_capitalize_words(self):
        self.assertEqual(capitalize_words("hello world"), "Hello World")

    def test_is_palindrome(self):
        self.assertTrue(is_palindrome("Never odd or even"))
        self.assertFalse(is_palindrome("python"))


if __name__ == "__main__":
    unittest.main()

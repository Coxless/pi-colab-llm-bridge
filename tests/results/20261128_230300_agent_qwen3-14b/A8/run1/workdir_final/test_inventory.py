import unittest

from inventory import Item, apply_bulk_discount, total_value_widget


class TestInventory(unittest.TestCase):
    def test_total_value_widget(self):
        items = [Item("WID-1", "w", 2.5, 4), Item("GAD-1", "g", 100, 1)]
        self.assertEqual(total_value_widget(items), 10.0)

    def test_apply_bulk_discount(self):
        items = [Item("A", "a", 100.0, 10), Item("B", "b", 50.0, 2), Item("C", "c", 80.0, 5)]
        out = apply_bulk_discount(items, min_qty=5, percent=25)
        self.assertEqual([i.price for i in out], [75.0, 50.0, 60.0])
        # original untouched
        self.assertEqual(items[0].price, 100.0)


if __name__ == "__main__":
    unittest.main()

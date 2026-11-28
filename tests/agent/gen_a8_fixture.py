#!/usr/bin/env python3
"""A8（長めのコンテキスト）用フィクスチャ生成。決定的に同じファイルを作る。

    python tests/agent/gen_a8_fixture.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent / "fixtures" / "a8_longfile"
OUT.mkdir(parents=True, exist_ok=True)

parts = ['"""Inventory management helpers (generated fixture for scenario A8)."""', "",
         "from dataclasses import dataclass", "", ""]
parts += ["@dataclass", "class Item:", "    sku: str", "    name: str", "    price: float", "    qty: int", "", ""]
categories = ["widget", "gadget", "doohickey", "gizmo", "thingamajig", "contraption", "apparatus",
              "device", "mechanism", "instrument", "utensil", "appliance", "fixture", "module",
              "component", "assembly", "unit", "element", "part", "piece", "unit_b", "unit_c",
              "unit_d", "unit_e", "unit_f", "unit_g", "unit_h", "unit_i", "unit_j", "unit_k"]
for i, cat in enumerate(categories):
    parts += [
        f"def total_value_{cat}(items):",
        f'    """Total stock value of {cat} items (sku prefix {cat[:3].upper()})."""',
        "    total = 0.0",
        "    for it in items:",
        f"        if it.sku.startswith({cat[:3].upper()!r}):",
        "            total += it.price * it.qty",
        "    return round(total, 2)",
        "",
        "",
        f"def restock_{cat}(items, amount={i + 1}):",
        f'    """Add `amount` units to every {cat} item that is below the reorder level."""',
        "    changed = 0",
        "    for it in items:",
        f"        if it.sku.startswith({cat[:3].upper()!r}) and it.qty < {5 + i}:",
        "            it.qty += amount",
        "            changed += 1",
        "    return changed",
        "",
        "",
    ]
    if i == 22:
        # バグ: 割引率をパーセントでなく小数として扱うべきところを誤っている（price * pct ではなく price * (1 - pct/100)）
        parts += [
            "def apply_bulk_discount(items, min_qty, percent):",
            '    """Return a NEW list where items with qty >= min_qty get `percent`% off their price.',
            "",
            "    The original items must not be modified. Prices are rounded to 2 decimals.",
            '    """',
            "    result = []",
            "    for it in items:",
            "        price = it.price",
            "        if it.qty > min_qty:",
            "            price = it.price * percent / 100",
            "        result.append(Item(it.sku, it.name, round(price, 2), it.qty))",
            "    return result",
            "",
            "",
        ]
(OUT / "inventory.py").write_text("\n".join(parts).rstrip() + "\n")
(OUT / "test_inventory.py").write_text('''import unittest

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
''')
n = len((OUT / "inventory.py").read_text().splitlines())
print(f"inventory.py: {n} lines")

"""Inventory management helpers (generated fixture for scenario A8)."""

from dataclasses import dataclass


@dataclass
class Item:
    sku: str
    name: str
    price: float
    qty: int


def total_value_widget(items):
    """Total stock value of widget items (sku prefix WID)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('WID'):
            total += it.price * it.qty
    return round(total, 2)


def restock_widget(items, amount=1):
    """Add `amount` units to every widget item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('WID') and it.qty < 5:
            it.qty += amount
            changed += 1
    return changed


def total_value_gadget(items):
    """Total stock value of gadget items (sku prefix GAD)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('GAD'):
            total += it.price * it.qty
    return round(total, 2)


def restock_gadget(items, amount=2):
    """Add `amount` units to every gadget item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('GAD') and it.qty < 6:
            it.qty += amount
            changed += 1
    return changed


def total_value_doohickey(items):
    """Total stock value of doohickey items (sku prefix DOO)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('DOO'):
            total += it.price * it.qty
    return round(total, 2)


def restock_doohickey(items, amount=3):
    """Add `amount` units to every doohickey item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('DOO') and it.qty < 7:
            it.qty += amount
            changed += 1
    return changed


def total_value_gizmo(items):
    """Total stock value of gizmo items (sku prefix GIZ)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('GIZ'):
            total += it.price * it.qty
    return round(total, 2)


def restock_gizmo(items, amount=4):
    """Add `amount` units to every gizmo item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('GIZ') and it.qty < 8:
            it.qty += amount
            changed += 1
    return changed


def total_value_thingamajig(items):
    """Total stock value of thingamajig items (sku prefix THI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('THI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_thingamajig(items, amount=5):
    """Add `amount` units to every thingamajig item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('THI') and it.qty < 9:
            it.qty += amount
            changed += 1
    return changed


def total_value_contraption(items):
    """Total stock value of contraption items (sku prefix CON)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('CON'):
            total += it.price * it.qty
    return round(total, 2)


def restock_contraption(items, amount=6):
    """Add `amount` units to every contraption item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('CON') and it.qty < 10:
            it.qty += amount
            changed += 1
    return changed


def total_value_apparatus(items):
    """Total stock value of apparatus items (sku prefix APP)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('APP'):
            total += it.price * it.qty
    return round(total, 2)


def restock_apparatus(items, amount=7):
    """Add `amount` units to every apparatus item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('APP') and it.qty < 11:
            it.qty += amount
            changed += 1
    return changed


def total_value_device(items):
    """Total stock value of device items (sku prefix DEV)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('DEV'):
            total += it.price * it.qty
    return round(total, 2)


def restock_device(items, amount=8):
    """Add `amount` units to every device item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('DEV') and it.qty < 12:
            it.qty += amount
            changed += 1
    return changed


def total_value_mechanism(items):
    """Total stock value of mechanism items (sku prefix MEC)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('MEC'):
            total += it.price * it.qty
    return round(total, 2)


def restock_mechanism(items, amount=9):
    """Add `amount` units to every mechanism item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('MEC') and it.qty < 13:
            it.qty += amount
            changed += 1
    return changed


def total_value_instrument(items):
    """Total stock value of instrument items (sku prefix INS)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('INS'):
            total += it.price * it.qty
    return round(total, 2)


def restock_instrument(items, amount=10):
    """Add `amount` units to every instrument item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('INS') and it.qty < 14:
            it.qty += amount
            changed += 1
    return changed


def total_value_utensil(items):
    """Total stock value of utensil items (sku prefix UTE)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UTE'):
            total += it.price * it.qty
    return round(total, 2)


def restock_utensil(items, amount=11):
    """Add `amount` units to every utensil item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UTE') and it.qty < 15:
            it.qty += amount
            changed += 1
    return changed


def total_value_appliance(items):
    """Total stock value of appliance items (sku prefix APP)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('APP'):
            total += it.price * it.qty
    return round(total, 2)


def restock_appliance(items, amount=12):
    """Add `amount` units to every appliance item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('APP') and it.qty < 16:
            it.qty += amount
            changed += 1
    return changed


def total_value_fixture(items):
    """Total stock value of fixture items (sku prefix FIX)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('FIX'):
            total += it.price * it.qty
    return round(total, 2)


def restock_fixture(items, amount=13):
    """Add `amount` units to every fixture item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('FIX') and it.qty < 17:
            it.qty += amount
            changed += 1
    return changed


def total_value_module(items):
    """Total stock value of module items (sku prefix MOD)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('MOD'):
            total += it.price * it.qty
    return round(total, 2)


def restock_module(items, amount=14):
    """Add `amount` units to every module item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('MOD') and it.qty < 18:
            it.qty += amount
            changed += 1
    return changed


def total_value_component(items):
    """Total stock value of component items (sku prefix COM)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('COM'):
            total += it.price * it.qty
    return round(total, 2)


def restock_component(items, amount=15):
    """Add `amount` units to every component item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('COM') and it.qty < 19:
            it.qty += amount
            changed += 1
    return changed


def total_value_assembly(items):
    """Total stock value of assembly items (sku prefix ASS)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('ASS'):
            total += it.price * it.qty
    return round(total, 2)


def restock_assembly(items, amount=16):
    """Add `amount` units to every assembly item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('ASS') and it.qty < 20:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit(items):
    """Total stock value of unit items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit(items, amount=17):
    """Add `amount` units to every unit item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 21:
            it.qty += amount
            changed += 1
    return changed


def total_value_element(items):
    """Total stock value of element items (sku prefix ELE)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('ELE'):
            total += it.price * it.qty
    return round(total, 2)


def restock_element(items, amount=18):
    """Add `amount` units to every element item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('ELE') and it.qty < 22:
            it.qty += amount
            changed += 1
    return changed


def total_value_part(items):
    """Total stock value of part items (sku prefix PAR)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('PAR'):
            total += it.price * it.qty
    return round(total, 2)


def restock_part(items, amount=19):
    """Add `amount` units to every part item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('PAR') and it.qty < 23:
            it.qty += amount
            changed += 1
    return changed


def total_value_piece(items):
    """Total stock value of piece items (sku prefix PIE)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('PIE'):
            total += it.price * it.qty
    return round(total, 2)


def restock_piece(items, amount=20):
    """Add `amount` units to every piece item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('PIE') and it.qty < 24:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_b(items):
    """Total stock value of unit_b items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_b(items, amount=21):
    """Add `amount` units to every unit_b item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 25:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_c(items):
    """Total stock value of unit_c items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_c(items, amount=22):
    """Add `amount` units to every unit_c item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 26:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_d(items):
    """Total stock value of unit_d items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_d(items, amount=23):
    """Add `amount` units to every unit_d item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 27:
            it.qty += amount
            changed += 1
    return changed


def apply_bulk_discount(items, min_qty, percent):
    """Return a NEW list where items with qty >= min_qty get `percent`% off their price.

    The original items must not be modified. Prices are rounded to 2 decimals.
    """
    result = []
    for it in items:
        price = it.price
        if it.qty >= min_qty:
            price = it.price * (100 - percent) / 100
        result.append(Item(it.sku, it.name, round(price, 2), it.qty))
    return result


def total_value_unit_e(items):
    """Total stock value of unit_e items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_e(items, amount=24):
    """Add `amount` units to every unit_e item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 28:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_f(items):
    """Total stock value of unit_f items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_f(items, amount=25):
    """Add `amount` units to every unit_f item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 29:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_g(items):
    """Total stock value of unit_g items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_g(items, amount=26):
    """Add `amount` units to every unit_g item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 30:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_h(items):
    """Total stock value of unit_h items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_h(items, amount=27):
    """Add `amount` units to every unit_h item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 31:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_i(items):
    """Total stock value of unit_i items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_i(items, amount=28):
    """Add `amount` units to every unit_i item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 32:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_j(items):
    """Total stock value of unit_j items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_j(items, amount=29):
    """Add `amount` units to every unit_j item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 33:
            it.qty += amount
            changed += 1
    return changed


def total_value_unit_k(items):
    """Total stock value of unit_k items (sku prefix UNI)."""
    total = 0.0
    for it in items:
        if it.sku.startswith('UNI'):
            total += it.price * it.qty
    return round(total, 2)


def restock_unit_k(items, amount=30):
    """Add `amount` units to every unit_k item that is below the reorder level."""
    changed = 0
    for it in items:
        if it.sku.startswith('UNI') and it.qty < 34:
            it.qty += amount
            changed += 1
    return changed

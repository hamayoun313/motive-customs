"""Inventory lifecycle.

1. Checkout creates an order and RESERVES stock (stock_reserved += qty) under row locks.
2. Payment confirmation COMMITS: on_hand -= qty, reserved -= qty (a SALE movement).
3. Unpaid orders that expire or are cancelled RELEASE their reservations.
4. Cancelling/refunding a paid order may RESTOCK units that were deducted.

All changes lock the variant rows (SELECT ... FOR UPDATE, ordered by id to avoid
deadlocks) and the database CHECK constraints stop quantities going negative.
"""
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Product, ProductVariant

from .models import StockMovement, StockReservation

NON_STOCK_TYPES = (Product.MADE_TO_ORDER, Product.SPECIAL_ORDER, Product.SERVICE)


class InsufficientStock(Exception):
    def __init__(self, variant, available):
        self.variant = variant
        self.available = available
        super().__init__(f"Only {available} of {variant} available")


def tracks_stock(variant):
    return variant.product.track_inventory and variant.product.purchase_type not in NON_STOCK_TYPES


def _lock(variant_ids):
    return {v.pk: v for v in ProductVariant.objects.select_for_update().select_related("product")
            .filter(pk__in=sorted(set(variant_ids))).order_by("pk")}


def _move(variant, reason, on_hand_delta=0, reserved_delta=0, note="", order=None, actor=None):
    variant.stock_on_hand += on_hand_delta
    variant.stock_reserved += reserved_delta
    if variant.stock_on_hand < 0 or variant.stock_reserved < 0:
        raise InsufficientStock(variant, max(variant.stock_on_hand - variant.stock_reserved, 0))
    variant.save(update_fields=["stock_on_hand", "stock_reserved", "updated_at"])
    return StockMovement.objects.create(
        variant=variant, reason=reason, on_hand_delta=on_hand_delta, reserved_delta=reserved_delta,
        on_hand_after=variant.stock_on_hand, reserved_after=variant.stock_reserved, note=note[:240],
        order=order, actor=actor,
    )


@transaction.atomic
def reserve_order(order, expires_at):
    items = [i for i in order.items.all() if i.variant_id]
    locked = _lock([i.variant_id for i in items])
    for item in items:
        v = locked[item.variant_id]
        if not tracks_stock(v):
            continue
        qty = item.quantity
        if v.available < qty and not v.allow_backorder:
            raise InsufficientStock(v, v.available)
        take = min(qty, v.available)
        if take <= 0:
            continue
        _move(v, StockMovement.RESERVE, reserved_delta=take, note=f"Checkout {order.number}", order=order)
        StockReservation.objects.create(variant=v, order=order, quantity=take, expires_at=expires_at)


@transaction.atomic
def commit_order(order):
    """Deduct stock for a paid order. Returns a list of (item, shortfall) for backorders."""
    items = [i for i in order.items.select_for_update().all() if i.variant_id]
    locked = _lock([i.variant_id for i in items])
    reservations = {r.variant_id: r for r in StockReservation.objects.select_for_update()
                    .filter(order=order, status=StockReservation.ACTIVE)}
    shortfalls = []
    for item in items:
        v = locked[item.variant_id]
        if not tracks_stock(v) or item.quantity_deducted >= item.quantity:
            continue
        needed = item.quantity - item.quantity_deducted
        res = reservations.get(v.pk)
        from_reserved = min(res.quantity, needed) if res else 0
        if from_reserved:
            _move(v, StockMovement.SALE, on_hand_delta=-from_reserved, reserved_delta=-from_reserved,
                  note=f"Paid order {order.number}", order=order)
        if res:
            res.status = StockReservation.COMMITTED
            res.save(update_fields=["status"])
        remaining = needed - from_reserved
        from_free = min(remaining, v.available)
        if from_free > 0:
            _move(v, StockMovement.SALE, on_hand_delta=-from_free,
                  note=f"Paid order {order.number} (unreserved)", order=order)
        item.quantity_deducted += from_reserved + from_free
        item.save(update_fields=["quantity_deducted"])
        if item.quantity_deducted < item.quantity:
            shortfalls.append((item, item.quantity - item.quantity_deducted))
    return shortfalls


@transaction.atomic
def release_order(order, note="Reservation released"):
    reservations = list(StockReservation.objects.select_for_update()
                        .filter(order=order, status=StockReservation.ACTIVE))
    if not reservations:
        return 0
    locked = _lock([r.variant_id for r in reservations])
    for r in reservations:
        _move(locked[r.variant_id], StockMovement.RELEASE, reserved_delta=-r.quantity, note=note, order=order)
        r.status = StockReservation.RELEASED
        r.save(update_fields=["status"])
    return len(reservations)


@transaction.atomic
def restock_items(order, quantities, actor=None, note="Restocked"):
    """quantities: {order_item_id: qty}. Only units actually deducted can be restocked."""
    items = {i.pk: i for i in order.items.select_for_update().filter(pk__in=quantities.keys())}
    locked = _lock([i.variant_id for i in items.values() if i.variant_id])
    restocked = 0
    for item_id, qty in quantities.items():
        item = items.get(item_id)
        if not item or not item.variant_id or qty <= 0:
            continue
        qty = min(qty, item.quantity_deducted - item.quantity_restocked)
        if qty <= 0:
            continue
        _move(locked[item.variant_id], StockMovement.RETURN, on_hand_delta=qty, note=note, order=order, actor=actor)
        item.quantity_restocked += qty
        item.save(update_fields=["quantity_restocked"])
        restocked += qty
    return restocked


@transaction.atomic
def adjust_stock(variant_id, *, delta=None, set_to=None, reason=StockMovement.ADJUSTMENT, note="", actor=None):
    v = _lock([variant_id])[variant_id]
    if set_to is not None:
        delta = int(set_to) - v.stock_on_hand
    delta = int(delta or 0)
    if v.stock_on_hand + delta < 0:
        raise ValueError("Stock on hand cannot go below zero.")
    if delta == 0:
        return None
    return _move(v, reason, on_hand_delta=delta, note=note, actor=actor)


def expire_stale_reservations(now=None):
    """Release stock held by unpaid orders whose checkout window has passed."""
    from apps.commerce.orders import expire_order
    from apps.commerce.models import Order

    now = now or timezone.now()
    count = 0
    for order in Order.objects.filter(payment_status__in=[Order.PAY_UNPAID, Order.PAY_FAILED],
                                      status=Order.PENDING_PAYMENT, reservation_expires_at__lt=now):
        if expire_order(order):
            count += 1
    return count

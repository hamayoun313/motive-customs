from django.db import transaction

from apps.catalog.models import ProductVariant

from .models import Cart, CartItem

SESSION_KEY = "cart_token"
MAX_QTY = 50


class CartError(Exception):
    pass


def get_cart(request, create=False):
    token = request.session.get(SESSION_KEY)
    cart = None
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user, status=Cart.OPEN).order_by("-updated_at").first()
    if cart is None and token:
        cart = Cart.objects.filter(token=token, status=Cart.OPEN).first()
        if cart and cart.user_id and (not request.user.is_authenticated or cart.user_id != request.user.pk):
            cart = None
    if cart is None and create:
        cart = Cart.objects.create(user=request.user if request.user.is_authenticated else None)
    if cart is not None and request.session.get(SESSION_KEY) != str(cart.token):
        request.session[SESSION_KEY] = str(cart.token)
    return cart


@transaction.atomic
def merge_on_login(request, user, session_token):
    """Fold a guest cart into the user's cart after they sign in."""
    if not session_token:
        return
    guest = Cart.objects.filter(token=session_token, status=Cart.OPEN, user__isnull=True).first()
    if guest is None:
        return
    mine = Cart.objects.filter(user=user, status=Cart.OPEN).order_by("-updated_at").first()
    if mine is None:
        guest.user = user
        guest.save(update_fields=["user", "updated_at"])
        request.session[SESSION_KEY] = str(guest.token)
        return
    for item in guest.items.all():
        existing = mine.items.filter(variant=item.variant).first()
        if existing:
            existing.quantity = min(existing.quantity + item.quantity, MAX_QTY)
            existing.save(update_fields=["quantity", "updated_at"])
        else:
            item.cart = mine
            item.save(update_fields=["cart", "updated_at"])
    guest.status = Cart.MERGED
    guest.save(update_fields=["status", "updated_at"])
    request.session[SESSION_KEY] = str(mine.token)


def _check_variant(variant):
    p = variant.product
    if not p.is_live or not variant.is_active:
        raise CartError("This product isn't available.")
    if not p.is_purchasable_online or variant.unit_price is None:
        raise CartError("This product is quote-only. Please request a quote instead.")


def add_item(cart, variant_id, quantity=1, vehicle_note=""):
    variant = ProductVariant.objects.select_related("product").filter(pk=variant_id).first()
    if variant is None:
        raise CartError("Product option not found.")
    _check_variant(variant)
    quantity = max(1, min(int(quantity), MAX_QTY))
    item, created = CartItem.objects.get_or_create(cart=cart, variant=variant, defaults={"quantity": quantity})
    new_qty = quantity if created else min(item.quantity + quantity, MAX_QTY)
    if not variant.can_fulfil(new_qty):
        if created:
            item.delete()
        raise CartError(f"Only {variant.available} available right now.")
    item.quantity = new_qty
    if vehicle_note:
        item.vehicle_note = vehicle_note[:160]
    item.save()
    cart.save(update_fields=["updated_at"])
    return item


def set_quantity(cart, item_id, quantity):
    item = cart.items.select_related("variant__product").filter(pk=item_id).first()
    if item is None:
        raise CartError("That item isn't in your cart.")
    quantity = int(quantity)
    if quantity <= 0:
        item.delete()
        return None
    quantity = min(quantity, MAX_QTY)
    if not item.variant.can_fulfil(quantity):
        raise CartError(f"Only {item.variant.available} available right now.")
    item.quantity = quantity
    item.save(update_fields=["quantity", "updated_at"])
    return item


def remove_item(cart, item_id):
    cart.items.filter(pk=item_id).delete()


def item_count(cart):
    if cart is None:
        return 0
    return sum(cart.items.values_list("quantity", flat=True))

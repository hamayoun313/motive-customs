"""Business metrics computed only from real records. Nothing here invents or pads numbers."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.catalog.models import Product, ProductVariant
from apps.commerce.models import Cart, Order, OrderItem
from apps.services.models import Enquiry, Quote

ZERO = Decimal("0.00")
PAID_STATES = [Order.PAY_PAID, Order.PAY_PARTIAL, Order.PAY_REFUNDED]


def paid_orders():
    return Order.objects.filter(payment_status__in=PAID_STATES, paid_at__isnull=False)


def period(days):
    end = timezone.localtime()
    start = (end - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return start, end


def sales_summary(start, end):
    qs = paid_orders().filter(paid_at__gte=start, paid_at__lte=end)
    agg = qs.aggregate(gross=Sum("total"), refunded=Sum("refunded_total"), n=Count("id"),
                       discounts=Sum("discount_total"), shipping=Sum("shipping_total"), gst=Sum("tax_total"))
    gross = agg["gross"] or ZERO
    refunded = agg["refunded"] or ZERO
    n = agg["n"] or 0
    return {
        "orders": n, "gross": gross, "refunded": refunded, "net": gross - refunded,
        "aov": (gross / n).quantize(Decimal("0.01")) if n else ZERO,
        "discounts": agg["discounts"] or ZERO, "shipping": agg["shipping"] or ZERO, "gst": agg["gst"] or ZERO,
    }


def daily_series(start, end):
    rows = (paid_orders().filter(paid_at__gte=start, paid_at__lte=end)
            .annotate(day=TruncDate("paid_at")).values("day")
            .annotate(total=Sum("total"), n=Count("id")).order_by("day"))
    by_day = {r["day"]: r for r in rows}
    out, d = [], start.date()
    while d <= end.date():
        r = by_day.get(d)
        out.append({"day": d, "total": r["total"] if r else ZERO, "n": r["n"] if r else 0})
        d += timedelta(days=1)
    return out


def bar_chart(series, width=720, height=180, key="total"):
    """Return SVG geometry for a simple bar chart (rendered server-side, no chart library)."""
    peak = max((float(p[key]) for p in series), default=0) or 1
    n = len(series) or 1
    gap = 2
    bw = max((width - gap * (n - 1)) / n, 1)
    bars = []
    for i, p in enumerate(series):
        h = (float(p[key]) / peak) * (height - 20)
        bars.append({"x": round(i * (bw + gap), 2), "y": round(height - h, 2), "w": round(bw, 2),
                     "h": round(h, 2), "label": p["day"].strftime("%a %-d %b"), "value": p[key], "n": p.get("n")})
    return {"bars": bars, "width": width, "height": height, "peak": peak}


def top_products(start, end, limit=10):
    return (OrderItem.objects.filter(order__in=paid_orders().filter(paid_at__gte=start, paid_at__lte=end))
            .values("product_id", "product_name").annotate(units=Sum("quantity"), revenue=Sum("line_total"))
            .order_by("-revenue")[:limit])


def sales_by_category(start, end):
    return (OrderItem.objects.filter(order__in=paid_orders().filter(paid_at__gte=start, paid_at__lte=end))
            .values(name=F("product__category__name")).annotate(revenue=Sum("line_total"), units=Sum("quantity"))
            .order_by("-revenue"))


def funnel(start, end):
    carts = Cart.objects.filter(created_at__gte=start, created_at__lte=end)
    with_items = carts.filter(items__isnull=False).distinct().count()
    checkouts = Order.objects.filter(placed_at__gte=start, placed_at__lte=end).values("cart").distinct().count()
    paid = paid_orders().filter(paid_at__gte=start, paid_at__lte=end).count()
    return {"carts": with_items, "checkouts": checkouts, "paid": paid,
            "abandoned": max(with_items - paid, 0)}


def enquiry_summary(start, end):
    qs = Enquiry.objects.filter(created_at__gte=start, created_at__lte=end)
    quotes = Quote.objects.filter(created_at__gte=start, created_at__lte=end).exclude(status=Quote.DRAFT)
    accepted = quotes.filter(status__in=[Quote.ACCEPTED, Quote.CONVERTED]).count()
    sent = quotes.count()
    return {
        "enquiries": qs.count(), "by_kind": qs.values("kind").annotate(n=Count("id")).order_by("-n"),
        "quotes_sent": sent, "quotes_accepted": accepted,
        "conversion": round(accepted * 100 / sent) if sent else None,
        "accepted_value": quotes.filter(status__in=[Quote.ACCEPTED, Quote.CONVERTED]).aggregate(
            v=Sum("total"))["v"] or ZERO,
    }


def operational():
    low = ProductVariant.objects.filter(
        is_active=True, product__track_inventory=True, product__status=Product.PUBLISHED,
        stock_on_hand__lte=F("stock_reserved") + F("low_stock_threshold"))
    return {
        "to_fulfil": Order.objects.filter(payment_status=Order.PAY_PAID, status__in=[
            Order.PAYMENT_CONFIRMED, Order.PROCESSING, Order.AWAITING_STOCK]).count(),
        "awaiting_stock": Order.objects.filter(status=Order.AWAITING_STOCK).count(),
        "open_enquiries": Enquiry.objects.filter(status__in=Enquiry.OPEN_STATUSES).count(),
        "new_enquiries": Enquiry.objects.filter(status=Enquiry.NEW).count(),
        "low_stock": low.count(),
        "unconfirmed_fitment_orders": Order.objects.filter(
            payment_status=Order.PAY_PAID, items__fitment_confirmation_required=True,
            status__in=[Order.PAYMENT_CONFIRMED, Order.PROCESSING]).distinct().count(),
        "drafts": Product.objects.filter(status=Product.DRAFT).count(),
    }


def customer_split(start, end):
    qs = paid_orders().filter(paid_at__gte=start, paid_at__lte=end)
    emails = list(qs.values_list("email", flat=True))
    returning = sum(1 for e in set(emails) if paid_orders().filter(email__iexact=e, paid_at__lt=start).exists())
    return {"unique": len(set(emails)), "returning": returning, "new": len(set(emails)) - returning,
            "guest": qs.filter(user__isnull=True).count(), "registered": qs.filter(user__isnull=False).count()}


def discount_usage(start, end):
    return (paid_orders().filter(paid_at__gte=start, paid_at__lte=end).exclude(discount_code="")
            .values("discount_code").annotate(n=Count("id"), amount=Sum("discount_total")).order_by("-n"))


def status_counts():
    return Order.objects.exclude(payment_status__in=[Order.PAY_EXPIRED]).values("status").annotate(
        n=Count("id")).order_by("status")

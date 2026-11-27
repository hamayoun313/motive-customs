from datetime import datetime, time

from django.shortcuts import render
from django.utils import timezone

from apps.commerce.models import Order
from apps.core.csvutil import csv_response
from apps.core.models import BusinessSettings
from apps.core.permissions import has_perm
from apps.services.models import Enquiry

from . import metrics
from .access import staff_required

RANGES = [(7, "7 days"), (30, "30 days"), (90, "90 days"), (365, "12 months")]


@staff_required("dashboard.view")
def home(request):
    user = request.user
    ctx = {"nav_key": "home", "ops": metrics.operational(), "business": BusinessSettings.load()}
    if has_perm(user, "analytics.view") or has_perm(user, "orders.view"):
        today = metrics.period(1)
        last30 = metrics.period(30)
        ctx.update(
            today=metrics.sales_summary(*today), month=metrics.sales_summary(*last30),
            chart=metrics.bar_chart(metrics.daily_series(*last30)),
        )
    if has_perm(user, "orders.view"):
        ctx["recent_orders"] = Order.objects.exclude(payment_status=Order.PAY_EXPIRED).order_by("-placed_at")[:8]
    if has_perm(user, "quotes.view"):
        ctx["recent_enquiries"] = Enquiry.objects.order_by("-created_at")[:6]
    return render(request, "dashboard/home.html", ctx)


def _range(request):
    try:
        days = int(request.GET.get("days", 30))
    except ValueError:
        days = 30
    start_s, end_s = request.GET.get("start"), request.GET.get("end")
    if start_s and end_s:
        try:
            tz = timezone.get_current_timezone()
            start = timezone.make_aware(datetime.combine(datetime.fromisoformat(start_s).date(), time.min), tz)
            end = timezone.make_aware(datetime.combine(datetime.fromisoformat(end_s).date(), time.max), tz)
            if start <= end:
                return start, end, None
        except ValueError:
            pass
    days = days if days in dict(RANGES) else 30
    start, end = metrics.period(days)
    return start, end, days


@staff_required("analytics.view")
def analytics(request):
    start, end, days = _range(request)
    series = metrics.daily_series(start, end)
    ctx = {
        "nav_key": "analytics", "ranges": RANGES, "days": days, "start": start, "end": end,
        "sales": metrics.sales_summary(start, end), "chart": metrics.bar_chart(series),
        "orders_chart": metrics.bar_chart(series, key="n"),
        "top": metrics.top_products(start, end), "by_category": metrics.sales_by_category(start, end),
        "funnel": metrics.funnel(start, end), "leads": metrics.enquiry_summary(start, end),
        "customers": metrics.customer_split(start, end), "discounts": metrics.discount_usage(start, end),
        "statuses": metrics.status_counts(),
    }
    if request.GET.get("export") == "csv":
        rows = [[p["day"].isoformat(), p["n"], p["total"]] for p in series]
        rows += [[], ["Product", "Units", "Revenue (AUD)"]]
        rows += [[t["product_name"], t["units"], t["revenue"]] for t in ctx["top"]]
        return csv_response(f"motive-sales-{start:%Y%m%d}-{end:%Y%m%d}.csv",
                            ["Date", "Paid orders", "Gross sales (AUD)"], rows)
    return render(request, "dashboard/analytics.html", ctx)

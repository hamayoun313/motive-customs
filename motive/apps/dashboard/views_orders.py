from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.commerce import orders as order_service
from apps.commerce.models import Order, OrderEvent, Shipment
from apps.core import audit
from apps.core.csvutil import csv_response
from apps.core.models import BusinessSettings
from apps.core.permissions import has_perm
from apps.payments import stripe_service
from apps.payments.models import Payment, Refund

from .access import require, staff_required


class ShipmentForm(forms.ModelForm):
    mark_shipped = forms.BooleanField(required=False, initial=True,
                                      label="Mark order as shipped and email the customer")

    class Meta:
        model = Shipment
        fields = ["carrier", "tracking_number", "tracking_url", "note"]


def _filtered_orders(request):
    qs = Order.objects.select_related("user").order_by("-placed_at")
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q) |
                       Q(last_name__icontains=q) | Q(phone__icontains=q) | Q(items__sku__icontains=q)).distinct()
    for f in ("status", "payment_status", "fulfilment_method"):
        if request.GET.get(f):
            qs = qs.filter(**{f: request.GET[f]})
    if request.GET.get("show") != "all" and not request.GET.get("payment_status"):
        qs = qs.exclude(payment_status=Order.PAY_EXPIRED)
    if request.GET.get("start"):
        qs = qs.filter(placed_at__date__gte=request.GET["start"])
    if request.GET.get("end"):
        qs = qs.filter(placed_at__date__lte=request.GET["end"])
    return qs


@staff_required("orders.view")
def orders(request):
    qs = _filtered_orders(request)
    if request.GET.get("export") == "csv":
        require(request, "orders.export")
        audit.log("orders.export", request=request, summary=f"Exported {qs.count()} orders")
        rows = ([o.number, timezone.localtime(o.placed_at).strftime("%Y-%m-%d %H:%M"), o.get_status_display(),
                 o.get_payment_status_display(), o.customer_name, o.email, o.phone, o.get_fulfilment_method_display(),
                 o.shipping_suburb, o.shipping_state, o.shipping_postcode, o.subtotal, o.discount_total,
                 o.shipping_total, o.tax_total, o.total, o.refunded_total, o.discount_code]
                for o in qs.iterator())
        return csv_response("motive-orders.csv", [
            "Order", "Placed", "Status", "Payment", "Customer", "Email", "Phone", "Fulfilment", "Suburb", "State",
            "Postcode", "Subtotal", "Discount", "Delivery", "GST included", "Total", "Refunded", "Discount code"],
            rows)
    page = Paginator(qs, 40).get_page(request.GET.get("page"))
    return render(request, "dashboard/orders.html", {
        "nav_key": "orders", "page": page, "statuses": Order.STATUS_CHOICES,
        "payment_statuses": Order.PAYMENT_STATUS_CHOICES, "fulfilment": Order.FULFILMENT_CHOICES,
    })


@staff_required("orders.view")
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related("user", "shipping_method").prefetch_related(
        "items__variant", "events__actor", "shipments", "payments", "refunds"), pk=pk)
    can_fulfil = has_perm(request.user, "orders.fulfil")
    shipment_form = ShipmentForm(prefix="ship")
    restockable = [i for i in order.items.all() if i.quantity_deducted - i.quantity_restocked > 0]
    return render(request, "dashboard/order_detail.html", {
        "nav_key": "orders", "order": order, "can_fulfil": can_fulfil,
        "can_refund": has_perm(request.user, "payments.refund") and order.is_paid,
        "statuses": [(s, l) for s, l in Order.STATUS_CHOICES if s in Order.STAFF_SETTABLE],
        "shipment_form": shipment_form, "restockable": restockable,
        "refundable": order.total - order.refunded_total, "stripe_ready": stripe_service.is_configured(),
        "events": order.events.all().order_by("-created_at"),
    })


@require_POST
@staff_required("orders.fulfil")
def order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        order_service.set_status(order, request.POST.get("status"), actor=request.user,
                                  note=request.POST.get("note", "")[:500], request=request,
                                  notify=bool(request.POST.get("notify")))
    except order_service.TransitionError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, "Order status updated.")
    return redirect("dashboard:order", pk=pk)


@require_POST
@staff_required("orders.fulfil")
def order_note(request, pk):
    order = get_object_or_404(Order, pk=pk)
    text = request.POST.get("note", "").strip()[:2000]
    if text:
        visible = bool(request.POST.get("customer_visible"))
        order_service.add_event(order, OrderEvent.NOTE, text, actor=request.user, customer_visible=visible)
        audit.log("order.note", request=request, target=order, summary=f"Note on {order.number}")
        messages.success(request, "Note added." + (" The customer can see it on their order page." if visible else ""))
    return redirect("dashboard:order", pk=pk)


@require_POST
@staff_required("orders.fulfil")
def order_shipment(request, pk):
    order = get_object_or_404(Order, pk=pk)
    form = ShipmentForm(request.POST, prefix="ship")
    if not order.is_paid:
        messages.error(request, "Only paid orders can be shipped.")
    elif form.is_valid():
        with transaction.atomic():
            s = form.save(commit=False)
            s.order = order
            s.save()
            order_service.add_event(order, OrderEvent.NOTE,
                                    f"Shipped with {s.carrier}" + (f" ({s.tracking_number})" if s.tracking_number else ""),
                                    actor=request.user, customer_visible=True)
            audit.log("order.shipment", request=request, target=order, summary=f"Shipment added to {order.number}")
            if form.cleaned_data["mark_shipped"]:
                try:
                    order_service.set_status(order, Order.SHIPPED, actor=request.user, request=request)
                except order_service.TransitionError as e:
                    messages.warning(request, f"Shipment saved, but status not changed: {e}")
        messages.success(request, "Shipment saved.")
    else:
        messages.error(request, "Please enter a carrier name. Tracking links must be full https:// URLs.")
    return redirect("dashboard:order", pk=pk)


@require_POST
@staff_required("payments.refund")
def order_refund(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)
    try:
        amount = Decimal(request.POST.get("amount", "0"))
    except InvalidOperation:
        messages.error(request, "Enter a valid refund amount.")
        return redirect("dashboard:order", pk=pk)
    reason = request.POST.get("reason", "").strip()
    if not reason:
        messages.error(request, "Please record a reason for the refund.")
        return redirect("dashboard:order", pk=pk)
    if request.POST.get("confirm") != "yes":
        messages.error(request, "Tick the confirmation box to issue a refund.")
        return redirect("dashboard:order", pk=pk)
    restock = {}
    for item in order.items.all():
        try:
            qty = int(request.POST.get(f"restock_{item.pk}", 0) or 0)
        except ValueError:
            qty = 0
        max_qty = item.quantity_deducted - item.quantity_restocked
        if 0 < qty <= max_qty:
            restock[item.pk] = qty
    try:
        refund = stripe_service.create_refund(order, amount, reason, restock=restock, actor=request.user,
                                              request=request)
    except (stripe_service.RefundError, stripe_service.PaymentConfigError) as e:
        messages.error(request, str(e))
    else:
        if refund.status == Refund.SUCCEEDED:
            messages.success(request, f"Refund of ${refund.amount} confirmed by Stripe.")
        elif refund.status == Refund.PENDING:
            messages.info(request, f"Refund of ${refund.amount} submitted. Stripe reports it as pending; the order "
                                   "updates automatically when Stripe confirms it.")
        else:
            messages.error(request, "Stripe did not complete the refund.")
    return redirect("dashboard:order", pk=pk)


@staff_required("orders.view")
def order_document(request, pk, kind):
    order = get_object_or_404(Order.objects.prefetch_related("items", "shipments"), pk=pk)
    if kind not in ("invoice", "packing-slip"):
        return redirect("dashboard:order", pk=pk)
    business = BusinessSettings.load()
    return render(request, "dashboard/order_document.html", {
        "order": order, "kind": kind, "business": business,
        "is_tax_invoice": (kind == "invoice" and business.gst_registered and bool(business.abn)
                           and business.tax_settings_confirmed and order.is_paid),
    })


@staff_required("payments.view")
def payments(request):
    qs = Payment.objects.select_related("order").order_by("-created_at")
    if request.GET.get("status"):
        qs = qs.filter(status=request.GET["status"])
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    refunds = Refund.objects.select_related("order", "created_by").order_by("-created_at")[:20]
    return render(request, "dashboard/payments.html", {
        "nav_key": "payments", "page": page, "refunds": refunds, "statuses": Payment.STATUS,
        "stripe_ready": stripe_service.is_configured(),
    })

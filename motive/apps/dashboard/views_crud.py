from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.core import audit
from apps.core.permissions import has_perm

from .access import staff_required
from .resources import REGISTRY


def _resource(request, key):
    res = REGISTRY.get(key)
    if res is None:
        raise Http404
    if not has_perm(request.user, res.perm):
        raise PermissionDenied
    return res


def _cell(obj, col):
    attr = col[1]
    if callable(attr):
        return attr(obj)
    val = getattr(obj, attr, "")
    return val() if callable(val) else val


def _filter_options(res, name):
    f = res.model._meta.get_field(name)
    if f.get_internal_type() == "BooleanField":
        return f.verbose_name, [("1", "Yes"), ("0", "No")]
    if f.choices:
        return f.verbose_name, [(str(k), v) for k, v in f.choices]
    if f.is_relation:
        return f.verbose_name, [(str(o.pk), str(o)) for o in f.related_model.objects.all()[:200]]
    return f.verbose_name, []


@staff_required()
def resource_list(request, key):
    res = _resource(request, key)
    qs = res.queryset()
    q = request.GET.get("q", "").strip()
    if q and res.search:
        cond = Q()
        for s in res.search:
            cond |= Q(**{f"{s}__icontains": q})
        qs = qs.filter(cond)
    active_filters = {}
    for name in res.filters:
        val = request.GET.get(name)
        if val in (None, ""):
            continue
        f = res.model._meta.get_field(name)
        if f.get_internal_type() == "BooleanField":
            qs = qs.filter(**{name: val == "1"})
        elif f.is_relation:
            qs = qs.filter(**{f"{name}_id": val})
        else:
            qs = qs.filter(**{name: val})
        active_filters[name] = val
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    rows = [{"obj": o, "cells": [_cell(o, c) for c in res.columns]} for o in page]
    filters = [(name, *_filter_options(res, name)) for name in res.filters]
    return render(request, "dashboard/resource_list.html", {
        "res": res, "rows": rows, "page": page, "q": q, "filters": filters, "active_filters": active_filters,
        "headings": [c[0] for c in res.columns], "nav_key": key,
    })


@staff_required()
def resource_edit(request, key, pk=None):
    res = _resource(request, key)
    obj = get_object_or_404(res.model, pk=pk) if pk else None
    if obj is None and not res.can_create:
        raise Http404
    Form = res.form_class()
    form = Form(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                instance = form.save(commit=False)
                form.save_media_uploads(instance, request.user)
                instance.save()
                form.save_m2m()
                audit.log(f"{key}.{'update' if obj else 'create'}", request=request, target=instance,
                          summary=f"{'Updated' if obj else 'Created'} {res.label.lower()}: {instance}"[:300],
                          data={"changed": form.changed_data})
        except ValidationError as e:
            for fieldname, errs in e.message_dict.items():
                form.add_error(fieldname if fieldname in form.fields else None, errs)
        except IntegrityError:
            form.add_error(None, "That conflicts with an existing record (for example a duplicate code or URL).")
        else:
            messages.success(request, f"{res.label} saved.")
            if "save_continue" in request.POST:
                return redirect("dashboard:resource_edit", key=key, pk=instance.pk)
            return redirect("dashboard:resource_list", key=key)
    return render(request, "dashboard/resource_form.html", {
        "res": res, "form": form, "obj": obj, "nav_key": key,
        "preview_url": res.preview(obj) if (obj and res.preview) else "",
    })


@staff_required()
def resource_delete(request, key, pk):
    res = _resource(request, key)
    if not res.can_delete:
        raise Http404
    obj = get_object_or_404(res.model, pk=pk)
    if request.method == "POST":
        label = str(obj)
        try:
            obj.delete()
        except ProtectedError:
            messages.error(request, f"Can't delete {label} because other records still use it. Deactivate it "
                                    "instead.")
            return redirect("dashboard:resource_edit", key=key, pk=pk)
        audit.log(f"{key}.delete", request=request, summary=f"Deleted {res.label.lower()}: {label}"[:300],
                  data={"pk": pk})
        messages.success(request, f"{res.label} deleted.")
        return redirect("dashboard:resource_list", key=key)
    return render(request, "dashboard/confirm_delete.html", {
        "res": res, "obj": obj, "nav_key": key, "cancel_url": reverse("dashboard:resource_edit", args=[key, pk])})

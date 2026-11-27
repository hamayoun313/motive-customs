from django.core.exceptions import ValidationError
from django.db import transaction

from apps.content.media import sanitise_attachment

from .models import Enquiry, EnquiryAttachment


def create_enquiry(*, kind, data, user=None, vehicle_photos=(), reference_photos=(), source_page=""):
    """Validate attachments first, then save the enquiry and notify by email."""
    from apps.notifications import emails

    processed = []
    for kind_label, files in ((EnquiryAttachment.VEHICLE, vehicle_photos), (EnquiryAttachment.REFERENCE, reference_photos)):
        for f in files or ():
            try:
                processed.append((kind_label, f.name, sanitise_attachment(f)))
            except ValidationError as e:
                raise ValidationError(f"{f.name}: {e.messages[0]}")

    fields = {f.name for f in Enquiry._meta.get_fields()}
    clean = {k: v for k, v in data.items() if k in fields and v not in (None,)}
    with transaction.atomic():
        enquiry = Enquiry.objects.create(kind=kind, user=user if user and user.is_authenticated else None,
                                         source_page=source_page[:200], **clean)
        for kind_label, name, content in processed:
            att = EnquiryAttachment(enquiry=enquiry, kind=kind_label, original_filename=name[:255])
            att.file.save("photo.webp", content, save=True)
    transaction.on_commit(lambda: emails.enquiry_received(enquiry))
    return enquiry

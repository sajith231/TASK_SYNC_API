from rest_framework.decorators import api_view
from rest_framework.response import Response
from datetime import datetime
from .models import PDC
from django.db import transaction


@api_view(["POST"])
def upload_pdc(request):
    """
    Upload PDC data
    client_id MUST be sent in request body
    """

    client_id = request.data.get("client_id")
    rows = request.data.get("data", [])

    if not client_id:
        return Response(
            {"success": False, "message": "client_id is required"},
            status=400
        )

    if not isinstance(rows, list):
        return Response(
            {"success": False, "message": "data must be a list"},
            status=400
        )

    with transaction.atomic():
        if request.query_params.get("append", "").lower() != "true":
            PDC.objects.filter(client_id=client_id).delete()
        for row in rows:
            # A cheque number identifies a PDC entry for a client.  Use the
            # full row as a deterministic fallback when it is absent.
            lookup = {"client_id": client_id, "chequeno": row.get("chequeno")}
            if not lookup["chequeno"]:
                lookup.update({"colndate": row.get("colndate"), "party": row.get("party")})
            PDC.objects.update_or_create(
                **lookup,
                defaults={
                    "chequedate": row.get("chequedate"),
                    "amount": row.get("amount"),
                    "colnstatus": row.get("colnstatus"),
                    "status": row.get("status"),
                },
            )

    return Response({
        "success": True,
        "client_id": client_id,
        "count": len(rows)
    })

from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import EventLog
from django.db import transaction


@api_view(["POST"])
def upload_eventlog(request):
    client_id = request.data.get("client_id")
    data = request.data.get("data", [])

    with transaction.atomic():
        if request.query_params.get("append", "").lower() != "true":
            EventLog.objects.filter(client_id=client_id).delete()
        for row in data:
            EventLog.objects.update_or_create(
                client_id=client_id,
                uid=row["uid"],
                defaults={
                    "edate": row["edate"],
                    "etime": row["etime"],
                    "sevent": row["sevent"],
                },
            )
    return Response({"success": True, "count": len(data)})

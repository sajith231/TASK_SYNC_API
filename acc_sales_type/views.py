import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import AccSalesType
from django.db import transaction


@csrf_exempt
def upload_acc_sales_types(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    client_id = request.GET.get("client_id")
    if not client_id:
        return JsonResponse({"error": "client_id required"}, status=400)

    try:
        data = json.loads(request.body or "[]")
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    # Upsert by the source-system key.  Keeping the existing rows avoids the
    # table-wide client delete and its lock contention during concurrent syncs.
    with transaction.atomic():
        if request.GET.get("append", "").lower() != "true":
            AccSalesType.objects.filter(client_id=client_id).delete()
        for row in data:
            cd = row.get("cd")
            if not cd:
                continue
            AccSalesType.objects.update_or_create(
                client_id=client_id,
                cd=cd,
                defaults={"name": row.get("name")},
            )

    return JsonResponse({
        "status": "success",
        "synced": len([row for row in data if row.get("cd")])
    })


def get_acc_sales_types(request):
    client_id = request.GET.get("client_id")

    qs = AccSalesType.objects.all()
    if client_id:
        qs = qs.filter(client_id=client_id)

    data = list(qs.values("cd", "name"))

    return JsonResponse({
        "status": "success",
        "count": len(data),
        "data": data
    })

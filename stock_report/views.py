from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.db import transaction
from .models import StockReport


@api_view(["POST"])
def upload_stock_report(request):
    try:
        client_id = request.GET.get("client_id")

        if not client_id:
            return Response({"error": "client_id is required"}, status=400)

        data = request.data
        if not isinstance(data, list):
            return Response({"error": "Expected list"}, status=400)

        with transaction.atomic():
            for i in data:
                # productcode is the stable SQL Anywhere product key; code is
                # retained as a fallback for older clients.
                productcode = i.get("productcode") or i.get("product_code")
                if not productcode:
                    continue
                StockReport.objects.update_or_create(
                    client_id=client_id,
                    productcode=productcode,
                    defaults={
                        "code": i.get("product_code") or i.get("code"),
                        "name": i.get("product_name") or i.get("name"),
                        "barcode": i.get("barcode"),
                        "bmrp": i.get("bmrp"),
                        "salesprice": i.get("salesprice"),
                        "quantity": i.get("quantity"),
                        "cost": i.get("cost"),
                    },
                )

        return Response({
            "status": "success",
            "client_id": client_id,
            "records": len(data)
        })

    except Exception as e:
        return Response({
            "status": "failed",
            "error": str(e)
        }, status=500)


@api_view(["GET"])
def get_stock_report(request):
    client_id = request.GET.get("client_id")

    if not client_id:
        return Response({"error": "client_id is required"}, status=400)

    qs = StockReport.objects.filter(client_id=client_id)
    return Response(list(qs.values()))

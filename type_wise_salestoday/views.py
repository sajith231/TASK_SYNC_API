from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import TypeWiseSalesToday
import logging, traceback

logger = logging.getLogger(__name__)


def aggregate_by_type(rows):
    """
    Aggregate the client's uploaded bill rows per TYPE.

    The client selects the rows for ITS OWN local today (its country timezone)
    and sends INVDATE on every row. We aggregate exactly what it sent instead
    of re-querying with the server's `CURRENT DATE` — SQLite's CURRENT DATE is
    UTC, which is a DIFFERENT calendar day than the client's country for the
    first hours of every Gulf/Asia day (e.g. Oman midnight is 20:00 UTC).

    Returns (rows_for_latest_date, latest_date_str).

    Each input row: {"TYPE": str, "NETTOTAL": number, "BILLNO": int,
                     "INVDATE": "YYYY-MM-DD"}
    """
    latest = None
    for r in rows:
        d = r.get("INVDATE") or r.get("invdate")
        if d:
            d = str(d)[:10]
            if latest is None or d > latest:
                latest = d

    agg = {}
    for r in rows:
        d = r.get("INVDATE") or r.get("invdate")
        d = str(d)[:10] if d else None
        if latest and d != latest:
            continue  # only the client's latest (local-today) rows

        t = r.get("TYPE") or r.get("type")
        try:
            net = float(r.get("NETTOTAL") or r.get("nettotal") or 0)
        except (TypeError, ValueError):
            net = 0.0

        cur = agg.setdefault(t, {"nettotal": 0.0, "billcount": 0})
        cur["nettotal"] += net
        cur["billcount"] += 1

    result = [
        {"TYPE": t, "NETTOTAL": v["nettotal"], "BILLCOUNT": v["billcount"]}
        for t, v in agg.items()
    ]
    return result, latest


class UploadTypeWiseSalesTodayAPI(APIView):
    """
    Upload TYPE wise sales summary for TODAY (today = the client's local day)
    """

    def post(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "client_id required"}, status=400)

        if not isinstance(request.data, list):
            return Response({"error": "Expected a list of type wise sales rows."}, status=400)

        try:
            aggregated, today = aggregate_by_type(request.data)

            if request.query_params.get("append", "").lower() != "true":
                TypeWiseSalesToday.objects.filter(client_id=client_id).delete()

            # `type` is the source key and is unique per client. Update the
            # matching summary row instead of deleting every client row.
            for r in aggregated:
                TypeWiseSalesToday.objects.update_or_create(
                    client_id=client_id,
                    type=r["TYPE"],
                    defaults={
                        "nettotal": r["NETTOTAL"],
                        "billcount": r["BILLCOUNT"],
                    },
                )

            return Response({
                "message": "Type wise sales today synced",
                "records": len(aggregated),
                "date": today
            }, status=201)

        except Exception as e:
            logger.error(traceback.format_exc())
            return Response({"error": str(e)}, status=500)


class GetTypeWiseSalesTodayAPI(APIView):
    """
    Get TYPE wise sales today
    """

    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "client_id required"}, status=400)

        qs = TypeWiseSalesToday.objects.filter(client_id=client_id)

        data = [{
            "TYPE": i.type,
            "NETTOTAL": str(i.nettotal),
            "BILLCOUNT": i.billcount
        } for i in qs]

        return Response({
            "count": len(data),
            "data": data
        }, status=200)

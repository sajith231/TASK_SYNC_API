from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from .models import AccUsers, Misel, AccMaster, AccLedgers, AccInvmast, CashAndBankAccMaster, AccTtServicemaster, SalesDaywise, SalesMonthwise,SalesToday, PurchaseToday
from .models import SalesReturnReport
import traceback
import logging

logger = logging.getLogger(__name__)


def _replace_or_append_snapshot(model, client_id, rows, make_object, append=False):
    """Replace one client's snapshot, or append a subsequent upload batch."""
    with transaction.atomic():
        if not append:
            model.objects.filter(client_id=client_id).delete()

        objects = [make_object(row, client_id) for row in rows]
        if objects:
            model.objects.bulk_create(objects, batch_size=1000)

        return len(objects)


def _clear_snapshot_for_new_upload(model, client_id, request):
    """Clear only this client's old snapshot before a non-appended upload."""
    if request.query_params.get('append', '').lower() != 'true':
        model.objects.filter(client_id=client_id).delete()


class UploadAccUsersAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of user items."}, status=400)

        try:
            with transaction.atomic():
                # Sync only fields owned by the source system. Existing rows
                # are updated in place, so notification_token and the database
                # row itself are preserved. Users missing from this payload are
                # also left untouched.
                for item in data:
                    AccUsers.objects.update_or_create(
                        id=item['id'],
                        client_id=client_id,
                        defaults={
                            'pass_field': item['pass'],
                            'role': item.get('role'),
                            'accountcode': item.get('accountcode'),
                        }
                    )

            return Response({"message": f"{len(data)} users uploaded for client_id {client_id}."}, status=201)

        except Exception as e:
            logger.error(f"Error in UploadAccUsersAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetAccUsersAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        users = AccUsers.objects.filter(client_id=client_id)
        data = [{
            "id": u.id,
            "pass": u.pass_field,
            "role": u.role,
            "accountcode": u.accountcode,
        } for u in users]

        return Response({"count": len(data), "users": data}, status=200)


class UploadMiselAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of misel items."}, status=400)

        try:
            _clear_snapshot_for_new_upload(Misel, client_id, request)
            for item in data:
                Misel.objects.update_or_create(
                    client_id=client_id,
                    firm_name=item.get('firm_name'),
                    defaults={
                        'address': item.get('address'),
                        'phones': item.get('phones'),
                        'mobile': item.get('mobile'),
                        'address1': item.get('address1'),
                        'address2': item.get('address2'),
                        'address3': item.get('address3'),
                        'pagers': item.get('pagers'),
                        'tinno': item.get('tinno'),
                    },
                )

            return Response({"message": f"{len(data)} misel records uploaded for client_id {client_id}."}, status=201)

        except Exception as e:
            logger.error(f"Error in UploadMiselAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetMiselAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        misel = Misel.objects.filter(client_id=client_id)
        data = [{
            "firm_name": m.firm_name,
            "address": m.address,
            "phones": m.phones,
            "mobile": m.mobile,
            "address1": m.address1,
            "address2": m.address2,
            "address3": m.address3,
            "pagers": m.pagers,
            "tinno": m.tinno
        } for m in misel]

        return Response({"count": len(data), "misel": data}, status=200)


class UploadAccMasterAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of acc_master items."}, status=400)

        try:
            count = _replace_or_append_snapshot(
                AccMaster,
                client_id,
                data,
                lambda item, cid: AccMaster(
                    code=item['code'],
                    client_id=cid,
                    name=item.get('name'),
                    super_code=item.get('super_code'),
                    opening_balance=item.get('opening_balance'),
                    debit=item.get('debit'),
                    credit=item.get('credit'),
                    place=item.get('place'),
                    phone2=item.get('phone2'),
                    openingdepartment=item.get('openingdepartment'),
                    area=item.get('area') or None,
                ),
                append=request.query_params.get('append', '').lower() == 'true',
            )
            return Response({"message": f"{count} acc_master records synced for client_id {client_id}."}, status=201)

        except Exception as e:
            logger.error(f"Error in UploadAccMasterAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetAccMasterAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        acc_master = AccMaster.objects.filter(client_id=client_id)
        data = [{
            "code": m.code,
            "name": m.name,
            "super_code": m.super_code if m.super_code else "",
            "opening_balance": str(m.opening_balance) if m.opening_balance is not None else None,
            "debit": str(m.debit) if m.debit is not None else None,
            "credit": str(m.credit) if m.credit is not None else None,
            "place": m.place,
            "phone2": m.phone2,
            "openingdepartment": m.openingdepartment,
            "area": m.area if m.area else ""
        } for m in acc_master]

        return Response({"count": len(data), "acc_master": data}, status=200)


class UploadAccLedgersAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of acc_ledgers items."}, status=400)

        try:
            count = _replace_or_append_snapshot(
                AccLedgers,
                client_id,
                data,
                lambda item, cid: AccLedgers(
                    client_id=cid,
                    code=item['code'],
                    entry_date=item.get('entry_date'),
                    voucher_no=item.get('voucher_no'),
                    particulars=item.get('particulars'),
                    debit=item.get('debit'),
                    credit=item.get('credit'),
                    entry_mode=item.get('entry_mode'),
                    narration=item.get('narration'),
                    super_code=item.get('super_code'),
                ),
                append=request.query_params.get('append', '').lower() == 'true',
            )
            return Response({"message": f"{count} acc_ledgers records synced for client_id {client_id}."}, status=201)

        except Exception as e:
            logger.error(f"Error in UploadAccLedgersAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetAccLedgersAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        acc_ledgers = AccLedgers.objects.filter(client_id=client_id)
        data = [{
            "code": l.code,
            "particulars": l.particulars,
            "debit": str(l.debit) if l.debit else None,
            "credit": str(l.credit) if l.credit else None,
            "entry_mode": l.entry_mode,
            "entry_date": l.entry_date.strftime('%Y-%m-%d') if l.entry_date else None,
            "voucher_no": l.voucher_no,
            "narration": l.narration,
            "super_code": l.super_code if l.super_code else ""
        } for l in acc_ledgers]

        return Response({"count": len(data), "acc_ledgers": data}, status=200)


from datetime import datetime
import traceback
from rest_framework.views import APIView
from rest_framework.response import Response

class UploadAccInvmastAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of acc_invmast items."}, status=400)

        try:
            count = _replace_or_append_snapshot(
                AccInvmast,
                client_id,
                data,
                lambda item, cid: AccInvmast(
                    client_id=cid,
                    slno=item.get('slno'),
                    modeofpayment=item.get('modeofpayment'),
                    customerid=item.get('customerid'),
                    invdate=(
                        datetime.strptime(item['invdate'], "%Y-%m-%d").date()
                        if item.get('invdate') else None
                    ),
                    nettotal=item.get('nettotal'),
                    paid=item.get('paid'),
                    bill_ref=item.get('bill_ref'),
                    userid=item.get('userid'),
                    type=item.get('type'),
                ),
                append=request.query_params.get('append', '').lower() == 'true',
            )

            return Response(
                {"message": f"{count} acc_invmast records synced for client_id {client_id}."},
                status=201
            )

        except Exception as e:
            logger.error(f"Error in UploadAccInvmastAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetAccInvmastAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        acc_invmast = AccInvmast.objects.filter(client_id=client_id)

        data = [{
            "slno": i.slno,              # ✅ NEW
            "modeofpayment": i.modeofpayment,
            "customerid": i.customerid,
            "invdate": i.invdate.strftime('%Y-%m-%d') if i.invdate else None,
            "nettotal": str(i.nettotal) if i.nettotal else None,
            "paid": str(i.paid) if i.paid else None,
            "bill_ref": i.bill_ref,

            # 🔹 NEW (only returned, nothing else changed)
            "userid": i.userid,
            "type": i.type,

        } for i in acc_invmast]

        return Response(
            {"count": len(data), "acc_invmast": data},
            status=200
        )

class UploadCashAndBankAccMasterAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of cashandbankaccmaster items."}, status=400)

        try:
            _clear_snapshot_for_new_upload(CashAndBankAccMaster, client_id, request)
            # Insert new records
            for item in data:
                CashAndBankAccMaster.objects.update_or_create(
                    client_id=client_id,
                    code=item['code'],
                    defaults={
                        'name': item['name'],
                        'super_code': item.get('super_code'),
                        'opening_balance': item.get('opening_balance'),
                        'opening_date': item.get('opening_date'),
                        'debit': item.get('debit'),
                        'credit': item.get('credit'),
                    },
                )

            return Response({"message": f"{len(data)} cashandbankaccmaster records uploaded for client_id {client_id}."}, status=201)

        except Exception as e:
            logger.error(f"Error in UploadCashAndBankAccMasterAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetCashAndBankAccMasterAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        cashandbankaccmaster = CashAndBankAccMaster.objects.filter(client_id=client_id)
        data = [{
            "code": m.code,
            "name": m.name,
            "super_code": m.super_code,
            "opening_balance": str(m.opening_balance) if m.opening_balance else None,
            "opening_date": m.opening_date.strftime('%Y-%m-%d') if m.opening_date else None,
            "debit": str(m.debit) if m.debit else None,
            "credit": str(m.credit) if m.credit else None,
        } for m in cashandbankaccmaster]

        return Response({"count": len(data), "cashandbankaccmaster": data}, status=200)


class UploadAccTtServicemasterAPI(APIView):
    def post(self, request):
        """
        Upload acc_tt_servicemaster data with enhanced error handling
        """
        try:
            data = request.data
            client_id = request.query_params.get('client_id')
            
            # Validation
            if not client_id:
                logger.error("Missing client_id in request")
                return Response({"error": "Missing client_id"}, status=400)

            # Resolve the client before clearing the previous snapshot.  The
            # old order referenced the local variable before assignment and
            # made every non-empty upload fail with HTTP 500.
            _clear_snapshot_for_new_upload(AccTtServicemaster, client_id, request)
            
            if not isinstance(data, list):
                logger.error(f"Expected list but got {type(data)}")
                return Response({"error": "Expected list"}, status=400)

            if len(data) == 0:
                logger.warning("Empty data array received")
                return Response({"message": "No data to upload"}, status=200)
            
            # Log first record for debugging
            logger.info(f"Received {len(data)} records. First record: {data[0] if data else 'None'}")
            
            # Insert new records
            created_count = 0
            for idx, row in enumerate(data):
                try:
                    # Validate required fields
                    if 'slno' not in row:
                        logger.error(f"Record {idx}: Missing 'slno' field. Data: {row}")
                        continue
                    
                    # Convert slno to integer if it's not already
                    slno_value = int(float(row['slno'])) if row['slno'] is not None else None
                    
                    if slno_value is None:
                        logger.error(f"Record {idx}: slno is None. Data: {row}")
                        continue
                    
                    AccTtServicemaster.objects.update_or_create(
                        client_id=client_id,
                        slno=slno_value,
                        defaults={
                            'type': row.get('type'),
                            'code': row.get('code'),
                            'name': row.get('name'),
                        },
                    )
                    created_count += 1
                    
                except Exception as row_error:
                    logger.error(f"Error processing record {idx}: {str(row_error)}. Data: {row}")
                    logger.error(traceback.format_exc())
                    continue
            
            logger.info(f"Successfully created {created_count} records")
            return Response({
                "message": f"{created_count} acc_tt_servicemaster rows uploaded successfully",
                "created": created_count,
                "total_received": len(data)
            }, status=201)
            
        except Exception as e:
            error_msg = f"Critical error in UploadAccTtServicemasterAPI: {str(e)}"
            logger.error(error_msg)
            logger.error(traceback.format_exc())
            return Response({"error": error_msg}, status=500)


class GetAccTtServicemasterAPI(APIView):
    def get(self, request):
        try:
            client_id = request.query_params.get('client_id')
            if not client_id:
                return Response({"error": "Missing client_id"}, status=400)

            rows = AccTtServicemaster.objects.filter(client_id=client_id)
            data = [{
                "slno": int(r.slno),
                "type": r.type,
                "code": r.code,
                "name": r.name
            } for r in rows]
            
            return Response({"count": len(data), "acc_tt_servicemaster": data}, status=200)
            
        except Exception as e:
            logger.error(f"Error in GetAccTtServicemasterAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)

# GET http://127.0.0.1:8000/api/get-users/?client_id=CLIENT001
# GET http://127.0.0.1:8000/api/get-misel/?client_id=CLIENT001
# GET http://127.0.0.1:8000/api/get-acc-master/?client_id=CLIENT001
# GET http://127.0.0.1:8000/api/get-acc-ledgers/?client_id=CLIENT001
# GET http://127.0.0.1:8000/api/get-acc-invmast/?client_id=CLIENT001



# NEW: Sales Today API Views
class UploadSalesTodayAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of sales_today items."}, status=400)

        try:
            _clear_snapshot_for_new_upload(SalesToday, client_id, request)
            for item in data:
                slno = item.get('slno') or item.get('SLNO')
                lookup = {'client_id': client_id, 'slno': slno} if slno is not None else {
                    'client_id': client_id, 'billno': item.get('billno') or item.get('BILLNO'),
                    'invdate': item.get('invdate') or item.get('INVDATE')
                }
                SalesToday.objects.update_or_create(
                    **lookup,
                    defaults={
                        'nettotal': item.get('nettotal') or item.get('NETTOTAL'),
                        'billno': item.get('billno') or item.get('BILLNO'),
                        'type': item.get('type') or item.get('TYPE'),
                        'userid': item.get('userid') or item.get('USERID'),
                        'invdate': item.get('invdate') or item.get('INVDATE'),
                        'customername': item.get('customername') or item.get('CUSTOMERNAME'),
                    },
                )

            return Response({
                "message": f"{len(data)} sales_today records synced for client_id {client_id}."
            }, status=201)

        except Exception as e:
            logger.error(f"Error in UploadSalesTodayAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)

class GetSalesTodayAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        sales_today = SalesToday.objects.filter(client_id=client_id).order_by('-invdate', '-billno')

        data = [{
            "slno": s.slno,
            "nettotal": str(s.nettotal) if s.nettotal else None,
            "billno": s.billno,
            "type": s.type,
            "userid": s.userid,
            "invdate": s.invdate.strftime('%Y-%m-%d') if s.invdate else None,
            "customername": s.customername
        } for s in sales_today]

        return Response({
            "count": len(data),
            "sales_today": data
        }, status=200)


# NEW: Purchase Today API Views
class UploadPurchaseTodayAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of purchase_today items."}, status=400)

        try:
            _clear_snapshot_for_new_upload(PurchaseToday, client_id, request)
            for item in data:
                PurchaseToday.objects.update_or_create(
                    client_id=client_id,
                    billno=item.get('billno'),
                    pbillno=item.get('pbillno'),
                    date=item.get('date'),
                    defaults={
                        'net': item.get('net'),
                        'total': item.get('total'),
                        'suppliername': item.get('suppliername'),
                    },
                )

            return Response({
                "message": f"{len(data)} purchase_today records uploaded for client_id {client_id}."
            }, status=201)

        except Exception as e:
            logger.error(f"Error in UploadPurchaseTodayAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetPurchaseTodayAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        purchase_today = PurchaseToday.objects.filter(client_id=client_id).order_by('-date', '-billno')
        data = [{
            "net": str(p.net) if p.net else None,
            "billno": p.billno,
            "pbillno": p.pbillno,
            "date": p.date.strftime('%Y-%m-%d') if p.date else None,
            "total": str(p.total) if p.total else None,
            "suppliername": p.suppliername
        } for p in purchase_today]

        return Response({"count": len(data), "purchase_today": data}, status=200)
    




class UploadSalesDaywiseAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of sales_daywise items."}, status=400)

        try:
            _clear_snapshot_for_new_upload(SalesDaywise, client_id, request)
            for item in data:
                SalesDaywise.objects.update_or_create(
                    client_id=client_id,
                    date=item.get('date'),
                    defaults={
                        'total_bills': item.get('total_bills', 0),
                        'total_amount': item.get('total_amount', 0),
                    },
                )

            return Response({
                "message": f"{len(data)} sales_daywise records uploaded for client_id {client_id}."
            }, status=201)

        except Exception as e:
            logger.error(f"Error in UploadSalesDaywiseAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetSalesDaywiseAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        sales_daywise = SalesDaywise.objects.filter(client_id=client_id).order_by('-date')
        data = [{
            "date": s.date.strftime('%Y-%m-%d') if s.date else None,
            "total_bills": s.total_bills,
            "total_amount": str(s.total_amount) if s.total_amount else "0.000"
        } for s in sales_daywise]

        return Response({"count": len(data), "sales_daywise": data}, status=200)


# NEW: Sales Monthwise API Views
class UploadSalesMonthwiseAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response(
                {"error": "Missing client_id in query parameters."},
                status=400
            )

        if not isinstance(data, list):
            return Response(
                {"error": "Expected a list of sales_monthwise items."},
                status=400
            )

        try:
            _clear_snapshot_for_new_upload(SalesMonthwise, client_id, request)
            for item in data:
                SalesMonthwise.objects.update_or_create(
                    client_id=client_id,
                    month_number=item.get('month_number'),
                    year=item.get('year'),
                    defaults={
                        'month_name': item.get('month_name'),
                        'total_bills': item.get('total_bills', 0),
                        'total_amount': item.get('total_amount', 0),
                    },
                )

            return Response({
                "message": f"{len(data)} sales_monthwise records uploaded for client_id {client_id}."
            }, status=201)

        except Exception as e:
            logger.error(
                f"Error in UploadSalesMonthwiseAPI: {str(e)}\n{traceback.format_exc()}"
            )
            return Response({"error": str(e)}, status=500)


class GetSalesMonthwiseAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        sales_monthwise = SalesMonthwise.objects.filter(client_id=client_id).order_by('year', 'month_number')
        data = [{
            "month_name": s.month_name,
            "month_number": s.month_number,
            "year": s.year,
            "total_bills": s.total_bills,
            "total_amount": str(s.total_amount) if s.total_amount else "0.000"
        } for s in sales_monthwise]

        return Response({"count": len(data), "sales_monthwise": data}, status=200)
    





class UploadSalesReturnReportAPI(APIView):
    def post(self, request):
        data = request.data
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        if not isinstance(data, list):
            return Response({"error": "Expected a list of salesreturn_report items."}, status=400)

        try:
            _clear_snapshot_for_new_upload(SalesReturnReport, client_id, request)
            for item in data:
                SalesReturnReport.objects.update_or_create(
                    client_id=client_id,
                    invno=item.get('invno'),
                    date=item.get('date'),
                    defaults={
                        'net': item.get('net'),
                        'customername': item.get('customername'),
                        'userid': item.get('userid'),
                    },
                )

            return Response({
                "message": f"{len(data)} salesreturn_report records uploaded for client_id {client_id}."
            }, status=201)

        except Exception as e:
            logger.error(f"Error in UploadSalesReturnReportAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({"error": str(e)}, status=500)


class GetSalesReturnReportAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')

        if not client_id:
            return Response({"error": "Missing client_id in query parameters."}, status=400)

        salesreturn_report = SalesReturnReport.objects.filter(client_id=client_id).order_by('-date', '-invno')
        data = [{
            "date": s.date.strftime('%Y-%m-%d') if s.date else None,
            "invno": s.invno,
            "net": str(s.net) if s.net else None,
            "customername": s.customername,
            "userid": s.userid
        } for s in salesreturn_report]

        return Response({"count": len(data), "salesreturn_report": data}, status=200)
    


from .models import PurchaseDaywise, PurchaseMonthwise

class UploadPurchaseDaywiseAPI(APIView):
    def post(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
        data = request.data
        if not isinstance(data, list):
            return Response({'error': 'Expected a list'}, status=400)
        _clear_snapshot_for_new_upload(PurchaseDaywise, client_id, request)
        created = 0
        for row in data:
            try:
                PurchaseDaywise.objects.update_or_create(
                    client_id=client_id,
                    date=row['date'],
                    defaults={
                        'total_bills': row.get('total_bills', 0),
                        'total_amount': row.get('total_amount', 0),
                    },
                )
                created += 1
            except Exception:
                continue
        return Response({'created': created}, status=201)


class GetPurchaseDaywiseAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
        qs = PurchaseDaywise.objects.filter(client_id=client_id).order_by('-date')
        data = list(qs.values('date', 'total_bills', 'total_amount', 'client_id'))
        return Response(data)


class UploadPurchaseMonthwiseAPI(APIView):
    def post(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
        data = request.data
        if not isinstance(data, list):
            return Response({'error': 'Expected a list'}, status=400)
        _clear_snapshot_for_new_upload(PurchaseMonthwise, client_id, request)
        created = 0
        for row in data:
            try:
                PurchaseMonthwise.objects.update_or_create(
                    client_id=client_id,
                    month_number=row['month_number'],
                    year=row['year'],
                    defaults={
                        'month_name': row['month_name'],
                        'total_bills': row.get('total_bills', 0),
                        'total_amount': row.get('total_amount', 0),
                    },
                )
                created += 1
            except Exception:
                continue
        return Response({'created': created}, status=201)


class GetPurchaseMonthwiseAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
        qs = PurchaseMonthwise.objects.filter(client_id=client_id).order_by('year', 'month_number')
        data = list(qs.values('month_name', 'month_number', 'year', 'total_bills', 'total_amount', 'client_id'))
        return Response(data)
    


# ============================================================
# ADD THESE LINES TO views.py
# (Do NOT change any existing code)
# ============================================================
 
# 1. Add to the existing import at the top of views.py:
#    from .models import SalesReturnDaywise, SalesReturnMonthwise
#
# 2. Paste the four classes below at the bottom of views.py.
# ============================================================
 
from .models import SalesReturnDaywise, SalesReturnMonthwise
 
 
class UploadSalesReturnDaywiseAPI(APIView):
    def post(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
 
        data = request.data
        if not isinstance(data, list):
            return Response({'error': 'Expected a list of salesreturn_daywise items.'}, status=400)
        _clear_snapshot_for_new_upload(SalesReturnDaywise, client_id, request)
 
        try:
            created = 0
            for row in data:
                try:
                    SalesReturnDaywise.objects.update_or_create(
                        client_id=client_id,
                        date=row['date'],
                        defaults={
                            'total_bills': row.get('total_bills', 0),
                            'total_amount': row.get('total_amount', 0),
                        },
                    )
                    created += 1
                except Exception:
                    continue
            return Response({'message': f'{created} salesreturn_daywise records uploaded for client_id {client_id}.'}, status=201)
        except Exception as e:
            logger.error(f"Error in UploadSalesReturnDaywiseAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({'error': str(e)}, status=500)
 
 
class GetSalesReturnDaywiseAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
 
        qs = SalesReturnDaywise.objects.filter(client_id=client_id).order_by('-date')
        data = [{
            'date': s.date.strftime('%Y-%m-%d') if s.date else None,
            'total_bills': s.total_bills,
            'total_amount': str(s.total_amount) if s.total_amount else '0.000',
        } for s in qs]
        return Response({'count': len(data), 'salesreturn_daywise': data}, status=200)
 
 
class UploadSalesReturnMonthwiseAPI(APIView):
    def post(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
 
        data = request.data
        if not isinstance(data, list):
            return Response({'error': 'Expected a list of salesreturn_monthwise items.'}, status=400)
        _clear_snapshot_for_new_upload(SalesReturnMonthwise, client_id, request)
 
        try:
            created = 0
            for row in data:
                try:
                    SalesReturnMonthwise.objects.update_or_create(
                        client_id=client_id,
                        month_number=row['month_number'],
                        year=row['year'],
                        defaults={
                            'month_name': row['month_name'],
                            'total_bills': row.get('total_bills', 0),
                            'total_amount': row.get('total_amount', 0),
                        },
                    )
                    created += 1
                except Exception:
                    continue
            return Response({'message': f'{created} salesreturn_monthwise records uploaded for client_id {client_id}.'}, status=201)
        except Exception as e:
            logger.error(f"Error in UploadSalesReturnMonthwiseAPI: {str(e)}\n{traceback.format_exc()}")
            return Response({'error': str(e)}, status=500)
 
 
class GetSalesReturnMonthwiseAPI(APIView):
    def get(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'error': 'client_id required'}, status=400)
 
        qs = SalesReturnMonthwise.objects.filter(client_id=client_id).order_by('year', 'month_number')
        data = [{
            'month_name': s.month_name,
            'month_number': s.month_number,
            'year': s.year,
            'total_bills': s.total_bills,
            'total_amount': str(s.total_amount) if s.total_amount else '0.000',
        } for s in qs]
        return Response({'count': len(data), 'salesreturn_monthwise': data}, status=200)

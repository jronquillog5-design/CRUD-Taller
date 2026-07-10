from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.db.models import F, Avg
from decimal import Decimal
from billing.models import Product, Supplier
from .models import Purchase, PurchaseDetail
from .forms import PurchaseForm, PurchaseDetailFormSet
from shared.mixins import ExportMixin


def _next_document_number(supplier):
    """Sugiere el número de factura para un proveedor: PREFIJO-0001."""
    letters = ''.join(ch for ch in supplier.name.upper() if ch.isalpha())
    prefix = letters[:3].ljust(3, 'X') if letters else 'PRV'
    next_seq = supplier.purchases.count() + 1
    return f'{prefix}-{next_seq:04d}'


def filter_purchases(request):
    qs = Purchase.objects.select_related('supplier').all()
    supplier = request.GET.get('supplier')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    year = request.GET.get('year')

    if supplier:
        qs = qs.filter(supplier_id=supplier)
    if date_from and date_to:
        qs = qs.filter(purchase_date__range=(date_from, date_to))
    if year:
        qs = qs.filter(purchase_date__year=year)

    return qs.distinct()


@login_required
def purchase_list(request):
    purchases = filter_purchases(request)
    return render(request, 'purchasing/purchase_list.html', {
        'items': purchases,
        'suppliers': Supplier.objects.all(),
    })


@login_required
def purchase_create(request):
    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        formset = PurchaseDetailFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            purchase = form.save(commit=False)
            purchase.save()

            formset.instance = purchase
            details = formset.save()

            subtotal = sum(d.subtotal for d in purchase.details.all())
            purchase.subtotal = subtotal
            purchase.tax = subtotal * Decimal('0.15')
            purchase.total = purchase.subtotal + purchase.tax
            purchase.save()

            # Una compra reabastece inventario: la venta resta, la compra suma
            for detail in purchase.details.all():
                Product.objects.filter(pk=detail.product_id).update(
                    stock=F('stock') + detail.quantity
                )

            messages.success(request, f'¡Compra #{purchase.id} creada! Total: ${purchase.total}')
            return redirect('purchasing:purchase_list')
    else:
        form = PurchaseForm()
        formset = PurchaseDetailFormSet()

    suppliers = [
        {'id': s.id, 'name': s.name, 'next_doc': _next_document_number(s)}
        for s in Supplier.objects.all()
    ]

    return render(request, 'purchasing/purchase_form.html', {
        'form': form,
        'formset': formset,
        'title': 'Crear Compra',
        'products': Product.objects.filter(is_active=True),
        'suppliers': suppliers,
    })


@login_required
def purchase_detail(request, pk):
    purchase = get_object_or_404(
        Purchase.objects.select_related('supplier')
                        .prefetch_related('details__product'),
        pk=pk
    )
    return render(request, 'purchasing/purchase_detail.html', {'purchase': purchase})


@login_required
def purchase_delete(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    if request.method == 'POST':
        purchase_id = purchase.id
        purchase.delete()
        messages.success(request, f'¡Compra #{purchase_id} eliminada!')
        return redirect('purchasing:purchase_list')
    return render(request, 'purchasing/purchase_confirm_delete.html', {'object': purchase})


@login_required
def purchase_report(request):
    """Reporte de costo promedio de compra por producto."""
    report = PurchaseDetail.objects.values('product__name', 'product__brand__name').annotate(
        avg_cost=Avg('unit_cost')
    )
    return render(request, 'purchasing/purchase_report.html', {'items': report})


class PurchaseExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Listado de Compras"
    export_filename = "compras"

    def get_export_queryset(self, request):
        return filter_purchases(request)

    def get_export_headers(self):
        return ['#', 'Proveedor', 'Nro. Documento', 'Fecha', 'Subtotal', 'IVA', 'Total']

    def get_export_row(self, obj):
        return [
            obj.id,
            str(obj.supplier),
            obj.document_number,
            obj.purchase_date.strftime('%d/%m/%Y'),
            float(obj.subtotal),
            float(obj.tax),
            float(obj.total),
        ]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


class PurchaseReportExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Reporte de Costo Promedio por Producto"
    export_filename = "reporte_compras"

    def get_export_queryset(self, request):
        return PurchaseDetail.objects.values('product__name', 'product__brand__name').annotate(
            avg_cost=Avg('unit_cost')
        )

    def get_export_headers(self):
        return ['Producto', 'Marca', 'Costo Promedio']

    def get_export_row(self, obj):
        return [
            obj['product__name'],
            obj['product__brand__name'] or '—',
            float(obj['avg_cost']),
        ]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.db import transaction
from django.utils import timezone

from billing.models import Invoice
from shared.mixins import ExportMixin
from .models import CobroFactura
from .forms import CobroFacturaForm


def _actualizar_estado_factura(factura):
    """Recalcula el estado de la factura en función de su saldo actual."""
    factura.estado = 'PAGADA' if factura.saldo <= 0 else 'PENDIENTE'
    factura.save(update_fields=['saldo', 'estado'])


def filter_facturas_pendientes(request):
    return Invoice.objects.select_related('customer').filter(estado='PENDIENTE', is_active=True)


@login_required
def factura_pendiente_list(request):
    facturas = filter_facturas_pendientes(request)
    return render(request, 'cobros/factura_pendiente_list.html', {'items': facturas})


class FacturaPendienteExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Facturas Pendientes de Cobro"
    export_filename = "facturas_pendientes"

    def get_export_queryset(self, request):
        return filter_facturas_pendientes(request)

    def get_export_headers(self):
        return ['#', 'Cliente', 'Fecha', 'Total', 'Saldo Pendiente']

    def get_export_row(self, obj):
        return [
            obj.id,
            str(obj.customer),
            obj.invoice_date.strftime('%d/%m/%Y'),
            float(obj.total),
            float(obj.saldo),
        ]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


@login_required
def cobro_create(request, factura_pk):
    factura = get_object_or_404(Invoice, pk=factura_pk)

    if not factura.is_active:
        messages.error(request, 'No se puede registrar un pago sobre una factura anulada.')
        return redirect('cobros:factura_pendiente_list')

    if factura.estado == 'PAGADA':
        messages.error(request, 'Esta factura ya está totalmente cancelada.')
        return redirect('cobros:cobro_historial', factura_pk=factura.pk)

    if request.method == 'POST':
        form = CobroFacturaForm(request.POST, invoice=factura)
        if form.is_valid():
            with transaction.atomic():
                cobro = form.save(commit=False)
                cobro.factura = factura
                cobro.save()

                factura.saldo = factura.saldo - cobro.valor
                _actualizar_estado_factura(factura)

            messages.success(request, f'¡Abono de ${cobro.valor} registrado! Saldo actual: ${factura.saldo}')
            return redirect('cobros:cobro_historial', factura_pk=factura.pk)
    else:
        form = CobroFacturaForm(initial={'fecha': timezone.now().date()}, invoice=factura)

    return render(request, 'cobros/cobro_form.html', {
        'form': form, 'factura': factura, 'title': 'Registrar Pago',
    })


@login_required
def cobro_historial(request, factura_pk):
    factura = get_object_or_404(Invoice.objects.select_related('customer'), pk=factura_pk)
    cobros = factura.cobros.all()
    return render(request, 'cobros/cobro_historial.html', {
        'factura': factura,
        'cobros': cobros,
        'total_abonado': factura.total - factura.saldo,
    })


class CobroExportView(LoginRequiredMixin, ExportMixin, View):
    """Exporta el historial de abonos de una factura puntual a PDF/Excel."""
    export_filename = "abonos"

    def get_export_queryset(self, request):
        factura = get_object_or_404(Invoice, pk=self.kwargs['factura_pk'])
        # Título corto: el nombre de hoja de Excel admite máximo 31 caracteres.
        self.export_title = f'Historial Factura #{factura.id}'
        self.export_filename = f'abonos_factura_{factura.id}'
        return factura.cobros.all()

    def get_export_headers(self):
        return ['#', 'Fecha', 'Valor', 'Observación']

    def get_export_row(self, obj):
        return [
            obj.id,
            obj.fecha.strftime('%d/%m/%Y'),
            float(obj.valor),
            obj.observacion or '—',
        ]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


@login_required
def cobro_update(request, pk):
    cobro = get_object_or_404(CobroFactura, pk=pk)
    factura = cobro.factura

    if not factura.is_active:
        messages.error(request, 'No se puede modificar un pago de una factura anulada.')
        return redirect('cobros:cobro_historial', factura_pk=factura.pk)

    if request.method == 'POST':
        form = CobroFacturaForm(request.POST, instance=cobro, invoice=factura, editing_valor=cobro.valor)
        if form.is_valid():
            valor_anterior = cobro.valor
            with transaction.atomic():
                cobro = form.save()
                factura.saldo = factura.saldo + valor_anterior - cobro.valor
                _actualizar_estado_factura(factura)
            messages.success(request, '¡Pago actualizado!')
            return redirect('cobros:cobro_historial', factura_pk=factura.pk)
    else:
        form = CobroFacturaForm(instance=cobro, invoice=factura, editing_valor=cobro.valor)

    return render(request, 'cobros/cobro_form.html', {
        'form': form, 'factura': factura, 'title': 'Editar Pago',
    })


@login_required
def cobro_delete(request, pk):
    cobro = get_object_or_404(CobroFactura, pk=pk)
    factura = cobro.factura

    if factura.estado == 'PAGADA':
        messages.error(request, 'No se puede eliminar un pago de una factura ya cancelada.')
        return redirect('cobros:cobro_historial', factura_pk=factura.pk)

    if request.method == 'POST':
        with transaction.atomic():
            valor = cobro.valor
            cobro.delete()

            nuevo_saldo = factura.saldo + valor
            if nuevo_saldo > factura.total:
                nuevo_saldo = factura.total
            factura.saldo = nuevo_saldo
            _actualizar_estado_factura(factura)

        messages.success(request, '¡Pago eliminado!')
        return redirect('cobros:cobro_historial', factura_pk=factura.pk)

    return render(request, 'cobros/cobro_confirm_delete.html', {'object': cobro, 'factura': factura})

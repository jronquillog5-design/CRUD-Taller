from django.db import models
from billing.models import Invoice


class CobroFactura(models.Model):
    """Abono registrado sobre una factura de venta a crédito."""
    factura = models.ForeignKey(
        Invoice, on_delete=models.PROTECT, related_name='cobros', verbose_name='Factura'
    )
    fecha = models.DateField(verbose_name='Fecha De Pago')
    valor = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Valor Pagado')
    observacion = models.TextField(blank=True, verbose_name='Observación')

    class Meta:
        verbose_name = 'Cobro De Factura'
        verbose_name_plural = 'Cobros De Factura'
        ordering = ['-fecha', '-id']

    def __str__(self):
        return f'Abono ${self.valor} - Factura #{self.factura_id}'

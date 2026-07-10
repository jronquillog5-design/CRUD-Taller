from django.db import models
from decimal import Decimal
from billing.models import Supplier, Product  # Reutilizamos modelos de billing


class Purchase(models.Model):
    """Cabecera de compra. Documenta una adquisición a un proveedor."""
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name='purchases', verbose_name='Proveedor'
    )
    document_number = models.CharField(
        max_length=20, verbose_name='Número De Factura De Proveedor'
    )
    purchase_date = models.DateTimeField(auto_now_add=True, verbose_name='Fecha De Compra')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='Subtotal')
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='IVA')
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='Total')
    is_active = models.BooleanField(default=True, verbose_name='Está Activo')

    class Meta:
        verbose_name = 'Compra'
        verbose_name_plural = 'Compras'
        ordering = ['-purchase_date']
        constraints = [
            models.UniqueConstraint(
                fields=['supplier', 'document_number'],
                name='unique_supplier_document_number'
            )
        ]

    def __str__(self):
        return f'Compra #{self.id} - {self.supplier}'


class PurchaseDetail(models.Model):
    """Líneas de compra. Cada fila es un producto adquirido."""
    purchase = models.ForeignKey(
        Purchase, on_delete=models.CASCADE, related_name='details', verbose_name='Compra'
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='purchase_details', verbose_name='Producto'
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name='Cantidad')
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Costo Unitario')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='Subtotal')

    class Meta:
        verbose_name = 'Detalle De Compra'
        verbose_name_plural = 'Detalles De Compra'

    def __str__(self):
        return f'{self.product.name} x {self.quantity}'

    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_cost
        super().save(*args, **kwargs)

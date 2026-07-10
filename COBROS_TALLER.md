# Taller — Módulo `cobros` (Caso FILA 1: Cobro de Facturas de Venta a Crédito)

Documento de acompañamiento del taller "Integración de Pagos de Créditos". Cubre el caso
**FILA 1** del enunciado: registrar los abonos que los clientes hacen sobre facturas emitidas
a crédito, calcular el saldo pendiente y actualizar el estado de la factura automáticamente.

No se implementó el caso FILA 2 (`pagos` sobre `Compra`) — quedó fuera de este taller a pedido
explícito.

## 1. Objetivo del caso

> Desarrollar un CRUD que permita registrar los abonos realizados por los clientes sobre las
> facturas emitidas a crédito.

Requerimientos cubiertos:

- Consultar únicamente las facturas pendientes de pago.
- Registrar uno o varios abonos.
- Mostrar el historial de pagos.
- Calcular automáticamente el saldo pendiente.
- Cambiar el estado de la factura cuando quede totalmente cancelada.

## 2. Reglas de negocio implementadas

| Regla del enunciado | Dónde se aplica |
|---|---|
| Una factura puede tener muchos pagos | `CobroFactura.factura` es `ForeignKey` a `Invoice` (relación 1→N) |
| No se puede pagar una factura anulada | `cobro_create` revisa `factura.is_active` antes de aceptar el pago |
| No se puede registrar un pago mayor al saldo | `CobroFacturaForm.clean_valor()` compara contra `invoice.saldo` |
| No permitir pagos negativos ni iguales a cero | `CobroFacturaForm.clean_valor()` |
| Saldo cero → Estado = PAGADA / con saldo → Estado = PENDIENTE | `_actualizar_estado_factura()` en `cobros/views.py`, se llama tras crear, editar o eliminar un pago |
| Eliminar pago solo si la factura no está pagada completamente | `cobro_delete` bloquea si `factura.estado == 'PAGADA'` |
| No dejar el saldo inconsistente al eliminar | El saldo se recalcula dentro de una transacción (`transaction.atomic()`) y se acota a `[0, total]` |

## 3. Qué se agregó / modificó

### App nueva: `cobros`

```
cobros/
├── models.py     → CobroFactura (factura FK, fecha, valor, observacion)
├── forms.py      → CobroFacturaForm (valida valor > 0 y valor <= saldo disponible)
├── views.py      → factura_pendiente_list, cobro_create, cobro_historial,
│                    cobro_update, cobro_delete
├── urls.py       → app_name = 'cobros'
├── admin.py
└── templates/cobros/
    ├── factura_pendiente_list.html
    ├── cobro_form.html
    ├── cobro_historial.html
    └── cobro_confirm_delete.html
```

### Cambios en `billing` (necesarios para soportar crédito)

- `Invoice`: se agregaron los campos `estado` (`PENDIENTE`/`PAGADA`) y `saldo`, y se añadió
  `'credit'` a `PAYMENT_CHOICES`.
- `invoice_create`: al guardar la factura, si el método de pago es `credit`, `saldo = total` y
  `estado = PENDIENTE`; en cualquier otro método (efectivo, tarjeta, PayPal) la factura queda
  pagada de inmediato (`saldo = 0`, `estado = PAGADA`).
- `invoice_annul` (nueva vista): permite anular una factura, necesaria para que la regla "no
  se puede pagar una factura anulada" sea comprobable.
- Filtro de facturas por **estado de pago** y por **cédula del cliente** en `invoice_list`
  (`filter_invoices`), reutilizado también en la exportación PDF/Excel.
- El formulario de factura no permite elegir "Crédito" cuando el cliente es "Consumidor
  Final" (validado en frontend y backend).

## 4. Reciclaje de código: qué se reutilizó y cómo

Este taller se apoyó deliberadamente en patrones ya existentes en el proyecto en vez de
inventar una arquitectura nueva. Detalle punto por punto:

### 4.1 Campo `is_active` reutilizado como "factura anulada"

`Invoice.is_active` ya existía en el modelo (heredado del patrón `Brand`/`Product`/`Customer`)
pero no se usaba para nada en las facturas. En lugar de crear un tercer valor de `estado`
(`ANULADA`), se reutilizó ese campo dormido:

```python
# is_active se reutiliza como bandera de "factura no anulada": False = ANULADA.
is_active = models.BooleanField(default=True, verbose_name='Está Activo')
estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='PAGADA', ...)
```

Así `estado` se mantiene igual de simple que en el PDF del caso (solo PENDIENTE/PAGADA) y la
regla de anulación se apoya en un campo que el proyecto ya sabía manejar.

### 4.2 Vistas: mismo esqueleto FBV que `invoice_create` / `invoice_delete` / `purchase_delete`

Ninguna vista de `cobros` usa `ListView`/`CreateView` genéricas. Se copió el mismo esqueleto de
función que ya usan `billing.views.invoice_delete` y `purchasing.views.purchase_delete`:
`login_required` → `get_object_or_404` → `if request.method == 'POST':` → `messages.success` →
`redirect(...)`. Por ejemplo, `cobro_delete` es prácticamente un calco de `invoice_delete`, solo
que antes de borrar valida la regla de negocio y recalcula el saldo de la factura padre.

### 4.3 Validación de formulario: mismo patrón que `ProductForm`

`ProductForm.clean_unit_price` ya mostraba el patrón "un método `clean_<campo>` que lanza
`forms.ValidationError`" para reglas simples (precio > 0). `CobroFacturaForm.clean_valor`
sigue exactamente esa misma receta, solo que además compara contra el saldo disponible de la
factura:

```python
def clean_valor(self):
    valor = self.cleaned_data.get('valor')
    if valor is None or valor <= 0:
        raise forms.ValidationError('El valor del pago debe ser mayor a cero.')
    if self.invoice is not None:
        saldo_disponible = self.invoice.saldo + self.editing_valor
        if valor > saldo_disponible:
            raise forms.ValidationError(...)
    return valor
```

### 4.4 Templates: clonados de `billing`, no reinventados

| Template nuevo | Clonado de | Qué se reutilizó |
|---|---|---|
| `cobros/cobro_form.html` | `billing/brand_form.html` | Card con header degradado, estructura de inputs con `input-group` e íconos |
| `cobros/cobro_historial.html` | `billing/invoice_detail.html` / `purchasing/purchase_detail.html` | Card de detalle con header degradado, tarjetas-resumen (`total`, `saldo`, `estado`) |
| `cobros/cobro_confirm_delete.html` | `billing/invoice_confirm_delete.html` | Confirmación de borrado con `card border-danger` |
| `cobros/factura_pendiente_list.html` | `billing/invoice_list.html` | Tabla con `table-hover`, badges de estado |
| `billing/invoice_confirm_annul.html` | `billing/invoice_confirm_delete.html` | Se cambió solo el color (`warning` en vez de `danger`) y el texto |

Todas siguen extendiendo `billing/base.html` (el layout madre con sidebar, topbar y mensajes),
por lo que el módulo se ve y se comporta exactamente igual que el resto del sistema sin CSS
adicional.

### 4.5 Constante compartida en vez de valor mágico duplicado

El DNI de "Consumidor Final" (`'9999999999'`) ya estaba *hardcodeado* dentro de
`get_consumidor_final()` en `billing/views.py`. Al necesitar el mismo valor en `InvoiceForm`
para bloquear el crédito, se extrajo a una constante de módulo reutilizable en vez de
duplicar el string:

```python
# billing/models.py
CONSUMIDOR_FINAL_DNI = '9999999999'
```

Ahora tanto `views.py` (`get_consumidor_final`) como `forms.py` (`InvoiceForm.clean`) importan
la misma constante — un solo lugar de verdad para ese valor.

### 4.6 Filtros: mismo patrón `filter_<entidad>(request)`

El proyecto ya tenía la convención `filter_products(request)`, `filter_customers(request)` y
`filter_purchases(request)`: una función de módulo que arma el queryset a partir de
`request.GET`, reutilizada tanto por la vista de listado como por la de exportación. Se agregó
`filter_invoices(request)` siguiendo el mismo molde, y se conectó también a
`InvoiceExportView` (antes exportaba `Invoice.objects.all()` sin filtrar), igual que ya hacía
`PurchaseExportView` con `filter_purchases`.

### 4.7 Transacciones (`transaction.atomic`)

Es la única pieza genuinamente nueva en cuanto a técnica (el resto del proyecto no usaba
transacciones explícitas), pedida puntualmente por el enunciado ("Utilizar transacciones para
garantizar la integridad de los datos al registrar o eliminar pagos"). Se aplicó en
`cobro_create`, `cobro_update` y `cobro_delete` para que el guardado/borrado del pago y el
recálculo de `saldo`/`estado` de la factura ocurran como una sola operación atómica.

## 5. Cómo probarlo

```powershell
python manage.py migrate
python manage.py runserver
```

1. Crear una factura nueva (`/invoices/create/`) con método de pago **Crédito** y un cliente
   distinto de "Consumidor Final".
2. Ir a **Cobros** en el sidebar (`/cobros/`) → aparece la factura como pendiente.
3. Registrar un abono parcial → el saldo baja y el estado sigue en `PENDIENTE`.
4. Registrar un abono por el resto del saldo → el estado cambia a `PAGADA` y la factura
   desaparece de la lista de pendientes.
5. Intentar eliminar un pago de una factura ya `PAGADA` → se bloquea con mensaje de error.
6. Anular una factura (`/invoices/<id>/annul/`) e intentar registrar un pago sobre ella → se
   bloquea con mensaje de error.

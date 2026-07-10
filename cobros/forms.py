from decimal import Decimal
from django import forms
from django.utils import timezone
from .models import CobroFactura


class CobroFacturaForm(forms.ModelForm):
    """Formulario para registrar/editar un abono sobre una factura a crédito."""

    fecha = forms.DateField(
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
    )

    class Meta:
        model = CobroFactura
        fields = ['fecha', 'valor', 'observacion']
        widgets = {
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'observacion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, invoice=None, editing_valor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.invoice = invoice
        self.editing_valor = editing_valor or Decimal('0')
        self.fields['observacion'].required = False

        self.hoy = timezone.now().date()
        self.fecha_minima = invoice.invoice_date.date() if invoice is not None else None

        # Restringe el selector de fecha del navegador al rango válido: desde la
        # fecha de la factura hasta hoy (no se permite un pago futuro).
        if self.fecha_minima is not None:
            self.fields['fecha'].widget.attrs['min'] = self.fecha_minima.isoformat()
        self.fields['fecha'].widget.attrs['max'] = self.hoy.isoformat()

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')
        if fecha is None:
            return fecha

        if fecha > self.hoy:
            raise forms.ValidationError('La fecha del pago no puede ser una fecha futura.')

        if self.fecha_minima is not None and fecha < self.fecha_minima:
            raise forms.ValidationError(
                f'La fecha del pago no puede ser anterior a la fecha de la factura '
                f'({self.fecha_minima.strftime("%d/%m/%Y")}).'
            )
        return fecha

    def clean_valor(self):
        valor = self.cleaned_data.get('valor')
        if valor is None or valor <= 0:
            raise forms.ValidationError('El valor del pago debe ser mayor a cero.')

        if self.invoice is not None:
            saldo_disponible = self.invoice.saldo + self.editing_valor
            if valor > saldo_disponible:
                raise forms.ValidationError(
                    f'El pago (${valor}) no puede ser mayor al saldo pendiente (${saldo_disponible}).'
                )
        return valor

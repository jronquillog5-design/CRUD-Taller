from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Brand, Product
from django.forms import inlineformset_factory
from .models import Invoice, InvoiceDetail, CONSUMIDOR_FINAL_DNI


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Correo Electrónico', widget=forms.EmailInput(attrs={'class':'form-control'}))
    first_name = forms.CharField(max_length=100, label='Nombre', widget=forms.TextInput(attrs={'class':'form-control'}))
    last_name = forms.CharField(max_length=100, label='Apellido', widget=forms.TextInput(attrs={'class':'form-control'}))
    class Meta:
        model = User
        fields = ['username','first_name','last_name','email','password1','password2']
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields: self.fields[f].widget.attrs['class'] = 'form-control'

class BrandForm(forms.ModelForm):
    class Meta:
        model = Brand
        fields = ['name', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class':'form-control'}),
            'description': forms.Textarea(attrs={'class':'form-control','rows':3}),
            'is_active': forms.CheckboxInput(attrs={'class':'form-check-input'}),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name','description','brand','group','suppliers','unit_price','stock','is_active','photo']

    def clean_unit_price(self):
        price = self.cleaned_data.get('unit_price')
        if price is None or price <= 0:
            raise forms.ValidationError('El precio debe ser mayor a 0.')
        return price

    def clean_stock(self):
        stock = self.cleaned_data.get('stock')
        if stock is None or stock <= 0:
            raise forms.ValidationError('El stock debe ser mayor a 0.')
        return stock


class InvoiceForm(forms.ModelForm):
    """Formulario para cabecera de factura."""
    class Meta:
        model = Invoice
        fields = ['customer', 'payment_method', 'cash_received',
                  'card_holder_name', 'card_last4', 'card_type',
                  'paypal_email', 'paypal_order_id']
        widgets = {
            'customer':        forms.Select(attrs={'class': 'form-select'}),
            'payment_method':  forms.Select(attrs={'class': 'form-select', 'id': 'payment_method'}),
            'cash_received':   forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'placeholder': '0.00'}),
            'card_holder_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'NOMBRE COMPLETO'}),
            'card_last4':      forms.HiddenInput(),
            'card_type':       forms.HiddenInput(),
            'paypal_email':    forms.HiddenInput(),
            'paypal_order_id': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ['cash_received', 'card_holder_name', 'card_last4', 'card_type',
                  'paypal_email', 'paypal_order_id']:
            self.fields[f].required = False

    def clean(self):
        cleaned_data = super().clean()
        method = cleaned_data.get('payment_method')
        customer = cleaned_data.get('customer')

        if method == 'credit' and customer and customer.dni == CONSUMIDOR_FINAL_DNI:
            raise forms.ValidationError(
                'La venta a crédito no está disponible para "Consumidor Final". '
                'Selecciona un cliente registrado.'
            )

        if method == 'cash':
            received = cleaned_data.get('cash_received')
            if not received:
                self.add_error('cash_received', 'El monto recibido es obligatorio para pago en efectivo.')
            # La validación de received >= total se hace en la vista (la vista conoce el total calculado)

        elif method == 'card':
            if not cleaned_data.get('card_last4'):
                raise forms.ValidationError('Ingresa los datos completos de la tarjeta de crédito.')
            if not cleaned_data.get('card_holder_name'):
                self.add_error('card_holder_name', 'El nombre del titular de la tarjeta es obligatorio.')

        elif method == 'paypal':
            if not cleaned_data.get('paypal_order_id'):
                raise forms.ValidationError('Debes completar el pago con PayPal antes de guardar la factura.')

        return cleaned_data


# Formset: permite agregar MÚLTIPLES detalles dentro de UNA factura
# extra=3: muestra 3 filas vacías para agregar productos
# can_delete=True: permite eliminar filas
InvoiceDetailFormSet = inlineformset_factory(
    Invoice,           # Modelo padre
    InvoiceDetail,     # Modelo hijo
    fields=['product', 'quantity', 'unit_price'],
    extra=1,           # 3 filas vacías para agregar
    can_delete=True,   # Checkbox para eliminar filas
    widgets={
        'product': forms.Select(attrs={'class': 'form-select'}),
        'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
    }
)
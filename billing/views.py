from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.views import View
from django.urls import reverse_lazy
from django.contrib.auth import login
from .models import *
from .forms import SignUpForm, BrandForm, ProductForm, InvoiceForm, InvoiceDetailFormSet
from django.http import HttpResponse, JsonResponse
from decimal import Decimal
from shared.mixins import ExportMixin, StaffRequiredMixin
from shared.decorators import audit_action


# == INICIO ==
@login_required
def home(request):
    context = {
        'total_brands': Brand.objects.count(),
        'total_products': Product.objects.count(),
        'total_customers': Customer.objects.count(),
        'total_invoices': Invoice.objects.count(),
        'recent_invoices': Invoice.objects.order_by('-invoice_date')[:5],
        'low_stock': Product.objects.filter(stock__lt=10),
    }
    return render(request, 'billing/home.html', context)

# === REGISTRO ===
class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = 'registration/signup.html'
    success_url = reverse_lazy('billing:brand_list')
    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response

# === BRAND (FBV) ===
@login_required
@audit_action("Listar Marcas")
def brand_list(request):
    brands = Brand.objects.all()
    return render(request, 'billing/brand_list.html', {'brands': brands})

@login_required
@audit_action("Crear Marca")
def brand_create(request):
    if request.method == 'POST':
        form = BrandForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, '¡Marca creada!')
            return redirect('billing:brand_list')
    else: form = BrandForm()
    return render(request, 'billing/brand_form.html', {'form':form, 'title':'Crear Marca'})

@login_required
@audit_action("Editar Marca")
def brand_update(request, pk):
    brand = get_object_or_404(Brand, pk=pk)
    if request.method == 'POST':
        form = BrandForm(request.POST, instance=brand)
        if form.is_valid():
            form.save()
            messages.success(request, '¡Marca actualizada!')
            return redirect('billing:brand_list')
    else: form = BrandForm(instance=brand)
    return render(request, 'billing/brand_form.html', {'form':form, 'title':'Editar Marca'})

@login_required
@audit_action("Eliminar Marca")
def brand_delete(request, pk):
    brand = get_object_or_404(Brand, pk=pk)
    if request.method == 'POST':
        brand.delete()
        messages.success(request, '¡Marca eliminada!')
        return redirect('billing:brand_list')
    return render(request, 'billing/brand_confirm_delete.html', {'object': brand})

# === PRODUCTGROUP (CBV) ===
class ProductGroupListView(LoginRequiredMixin, ListView):
    model = ProductGroup; template_name = 'billing/productgroup_list.html'; context_object_name = 'items'
class ProductGroupCreateView(LoginRequiredMixin, CreateView):
    model = ProductGroup; fields = ['name','is_active']; template_name = 'billing/productgroup_form.html'; success_url = reverse_lazy('billing:productgroup_list')
class ProductGroupUpdateView(LoginRequiredMixin, UpdateView):
    model = ProductGroup; fields = ['name','is_active']; template_name = 'billing/productgroup_form.html'; success_url = reverse_lazy('billing:productgroup_list')
class ProductGroupDeleteView(LoginRequiredMixin, StaffRequiredMixin, DeleteView):
    model = ProductGroup; template_name = 'billing/productgroup_confirm_delete.html'; success_url = reverse_lazy('billing:productgroup_list')

# === SUPPLIER (CBV) ===
class SupplierListView(LoginRequiredMixin, ListView):
    model = Supplier; template_name = 'billing/supplier_list.html'; context_object_name = 'items'
class SupplierCreateView(LoginRequiredMixin, CreateView):
    model = Supplier; fields = ['name','contact_name','email','phone','address','is_active']; template_name = 'billing/supplier_form.html'; success_url = reverse_lazy('billing:supplier_list')
class SupplierUpdateView(LoginRequiredMixin, UpdateView):
    model = Supplier; fields = ['name','contact_name','email','phone','address','is_active']; template_name = 'billing/supplier_form.html'; success_url = reverse_lazy('billing:supplier_list')
class SupplierDeleteView(LoginRequiredMixin, StaffRequiredMixin, DeleteView):
    model = Supplier; template_name = 'billing/supplier_confirm_delete.html'; success_url = reverse_lazy('billing:supplier_list')
class SupplierDetailView(LoginRequiredMixin, DetailView):
    model = Supplier
    template_name = 'billing/supplier_detail.html'
    context_object_name = 'supplier'

# === PRODUCT (CBV) ===

def filter_products(request):
    qs = Product.objects.all()
    name = request.GET.get('name')
    brand = request.GET.get('brand')
    group = request.GET.get('group')
    supplier = request.GET.get('supplier')
    price_min = request.GET.get('price_min')
    price_max = request.GET.get('price_max')
    stock_min = request.GET.get('stock_min')
    stock_max = request.GET.get('stock_max')

    if name:
        qs = qs.filter(name__icontains=name)
    if brand:
        qs = qs.filter(brand_id=brand)
    if group:
        qs = qs.filter(group_id=group)
    if supplier:
        qs = qs.filter(suppliers__id=supplier)
    if price_min:
        qs = qs.filter(unit_price__gte=price_min)
    if price_max:
        qs = qs.filter(unit_price__lte=price_max)
    if stock_min:
        qs = qs.filter(stock__gte=stock_min)
    if stock_max:
        qs = qs.filter(stock__lte=stock_max)

    return qs.distinct()


class ProductListView(LoginRequiredMixin, ListView):
    model = Product
    template_name = 'billing/product_list.html'
    context_object_name = 'items'
    paginate_by = 8

    def get_queryset(self):
        return filter_products(self.request)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['brands'] = Brand.objects.all()
        context['groups'] = ProductGroup.objects.all()
        context['suppliers'] = Supplier.objects.all()
        context['total_count'] = filter_products(self.request).count()

        get_params = self.request.GET.copy()
        get_params.pop('page', None)
        context['querystring'] = get_params.urlencode()

        return context


class ProductExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Listado de Productos"
    export_filename = "products"

    def get_export_queryset(self, request):
        return filter_products(request)

    def get_export_headers(self):
        return ['Nombre', 'Marca', 'Grupo', 'Precio', 'Stock', 'Balance', 'Proveedores']

    def get_export_row(self, obj):
        suppliers = ", ".join([s.name for s in obj.suppliers.all()])
        balance = obj.unit_price * obj.stock
        return [obj.name, obj.brand.name, obj.group.name, float(obj.unit_price), obj.stock, float(balance), suppliers]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


class ProductCreateView(LoginRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'billing/product_form.html'
    success_url = reverse_lazy('billing:product_list')

class ProductUpdateView(LoginRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'billing/product_form.html'
    success_url = reverse_lazy('billing:product_list')

class ProductDeleteView(LoginRequiredMixin, StaffRequiredMixin, DeleteView):
    model = Product; template_name = 'billing/product_confirm_delete.html'; success_url = reverse_lazy('billing:product_list')

class ProductDetailView(LoginRequiredMixin, DetailView):
    model = Product
    template_name = 'billing/product_detail.html'
    context_object_name = 'product'

# === CUSTOMER (CBV) ===
def filter_customers(request):
    qs = Customer.objects.all()
    name = request.GET.get('name')
    dni = request.GET.get('dni')
    email = request.GET.get('email')
    status = request.GET.get('status')

    if name:
        qs = qs.filter(first_name__icontains=name) | qs.filter(last_name__icontains=name)
    if dni:
        qs = qs.filter(dni__icontains=dni)
    if email:
        qs = qs.filter(email__icontains=email)
    if status == 'active':
        qs = qs.filter(is_active=True)
    elif status == 'inactive':
        qs = qs.filter(is_active=False)

    return qs.distinct()


class CustomerListView(LoginRequiredMixin, ListView):
    model = Customer
    template_name = 'billing/customer_list.html'
    context_object_name = 'items'

    def get_queryset(self):
        return filter_customers(self.request)


class CustomerExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Listado de Clientes"
    export_filename = "customers"

    def get_export_queryset(self, request):
        return filter_customers(request)

    def get_export_headers(self):
        return ['DNI', 'Apellido', 'Nombre', 'Email', 'Teléfono', 'Estado']

    def get_export_row(self, obj):
        return [
            obj.dni,
            obj.last_name,
            obj.first_name,
            obj.email or '—',
            obj.phone or '—',
            'Activo' if obj.is_active else 'Inactivo',
        ]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


class BrandExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Listado de Marcas"
    export_filename = "marcas"

    def get_export_queryset(self, request):
        return Brand.objects.all()

    def get_export_headers(self):
        return ['Nombre', 'Activo', 'Fecha de Creación']

    def get_export_row(self, obj):
        return [obj.name, 'Sí' if obj.is_active else 'No', obj.created_at.strftime('%d/%m/%Y')]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


class ProductGroupExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Grupos de Productos"
    export_filename = "grupos"

    def get_export_queryset(self, request):
        return ProductGroup.objects.all()

    def get_export_headers(self):
        return ['Nombre', 'Activo']

    def get_export_row(self, obj):
        return [obj.name, 'Sí' if obj.is_active else 'No']

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


class SupplierExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Listado de Proveedores"
    export_filename = "proveedores"

    def get_export_queryset(self, request):
        return Supplier.objects.all()

    def get_export_headers(self):
        return ['Nombre', 'Contacto', 'Correo', 'Teléfono', 'Dirección', 'Activo']

    def get_export_row(self, obj):
        return [
            obj.name,
            obj.contact_name or '—',
            obj.email or '—',
            obj.phone or '—',
            obj.address or '—',
            'Activo' if obj.is_active else 'Inactivo',
        ]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


class InvoiceExportView(LoginRequiredMixin, ExportMixin, View):
    export_title = "Listado de Facturas"
    export_filename = "facturas"

    def get_export_queryset(self, request):
        return filter_invoices(request)

    def get_export_headers(self):
        return ['#', 'Cliente', 'Fecha', 'Subtotal', 'IVA', 'Total', 'Saldo', 'Estado']

    def get_export_row(self, obj):
        return [
            obj.id,
            str(obj.customer),
            obj.invoice_date.strftime('%d/%m/%Y'),
            float(obj.subtotal),
            float(obj.tax),
            float(obj.total),
            float(obj.saldo),
            obj.get_estado_display(),
        ]

    def get(self, request, *args, **kwargs):
        fmt = kwargs.get('fmt')
        if fmt == 'pdf':
            return self.export_pdf(request)
        return self.export_excel(request)


class CustomerCreateView(LoginRequiredMixin, CreateView):
    model = Customer; fields = ['dni','first_name','last_name','email','phone','address','is_active']; template_name = 'billing/customer_form.html'; success_url = reverse_lazy('billing:customer_list')
class CustomerUpdateView(LoginRequiredMixin, UpdateView):
    model = Customer; fields = ['dni','first_name','last_name','email','phone','address','is_active']; template_name = 'billing/customer_form.html'; success_url = reverse_lazy('billing:customer_list')
class CustomerDeleteView(LoginRequiredMixin, StaffRequiredMixin, DeleteView):
    model = Customer; template_name = 'billing/customer_confirm_delete.html'; success_url = reverse_lazy('billing:customer_list')
class CustomerDetailView(LoginRequiredMixin, DetailView):
    model = Customer
    template_name = 'billing/customer_detail.html'
    context_object_name = 'customer'

# =============================================
# CRUD DE INVOICE - VISTAS BASADAS EN FUNCIONES
# =============================================

def filter_invoices(request):
    qs = Invoice.objects.select_related('customer').all()
    estado = request.GET.get('estado')
    dni = request.GET.get('dni')

    if estado in ('PENDIENTE', 'PAGADA'):
        qs = qs.filter(estado=estado)
    if dni:
        qs = qs.filter(customer__dni__icontains=dni)

    return qs


@login_required
def invoice_list(request):
    invoices = filter_invoices(request)
    return render(request, 'billing/invoice_list.html', {'items': invoices})


def get_consumidor_final():
    customer, _ = Customer.objects.get_or_create(
        dni=CONSUMIDOR_FINAL_DNI,
        defaults={
            'first_name': 'Consumidor',
            'last_name': 'Final',
            'is_active': True,
        }
    )
    return customer


@login_required
def invoice_create(request):
    consumidor_final = get_consumidor_final()
    title = 'Crear Factura'

    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceDetailFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            invoice = form.save(commit=False)
            invoice.save()

            formset.instance = invoice
            formset.save()

            subtotal = sum(d.subtotal for d in invoice.details.all())
            invoice.subtotal = subtotal
            invoice.tax = subtotal * Decimal('0.15')
            invoice.total = invoice.subtotal + invoice.tax

            if invoice.payment_method == 'cash':
                if not invoice.cash_received or invoice.cash_received < invoice.total:
                    faltante = invoice.total - (invoice.cash_received or 0)
                    messages.error(request, f'El monto recibido es insuficiente. Faltan ${faltante:.2f}.')
                    invoice.delete()
                    return render(request, 'billing/invoice_form.html', {
                        'form': form, 'formset': formset,
                        'title': title,
                        'products': Product.objects.filter(is_active=True),
                        'consumidor_final_id': consumidor_final.id,
                    })
                invoice.cash_change = invoice.cash_received - invoice.total
                invoice.saldo = 0
                invoice.estado = 'PAGADA'
            elif invoice.payment_method == 'credit':
                # Venta a crédito: no se cobra nada al momento, queda pendiente.
                invoice.cash_change = None
                invoice.saldo = invoice.total
                invoice.estado = 'PENDIENTE'
            else:
                invoice.cash_change = None
                invoice.saldo = 0
                invoice.estado = 'PAGADA'

            invoice.save()
            messages.success(request, f'¡Factura #{invoice.id} creada! Total: ${invoice.total}')
            return redirect('billing:invoice_list')
    else:
        form = InvoiceForm()
        formset = InvoiceDetailFormSet()

    return render(request, 'billing/invoice_form.html', {
        'form': form,
        'formset': formset,
        'title': title,
        'products': Product.objects.filter(is_active=True),
        'consumidor_final_id': consumidor_final.id,
    })


@login_required
def customer_quick_create(request):
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'errors': {'general': 'Método no permitido.'}})

    from shared.validators import validate_cedula_ec
    from django.core.exceptions import ValidationError as DjangoValidationError

    dni        = request.POST.get('dni', '').strip()
    first_name = request.POST.get('first_name', '').strip()
    last_name  = request.POST.get('last_name', '').strip()
    email      = request.POST.get('email', '').strip()
    phone      = request.POST.get('phone', '').strip()

    errors = {}
    if not dni:        errors['dni']        = 'La cédula es requerida.'
    if not first_name: errors['first_name'] = 'El nombre es requerido.'
    if not last_name:  errors['last_name']  = 'El apellido es requerido.'

    if not errors:
        try:
            validate_cedula_ec(dni)
        except DjangoValidationError as e:
            errors['dni'] = e.message

    if not errors:
        if Customer.objects.filter(dni=dni).exists():
            errors['dni'] = 'Ya existe un cliente registrado con esa cédula.'

    if errors:
        return JsonResponse({'ok': False, 'errors': errors})

    customer = Customer.objects.create(
        dni=dni,
        first_name=first_name,
        last_name=last_name,
        email=email or None,
        phone=phone or None,
        is_active=True,
    )
    full_name = f'{first_name} {last_name} — {dni}'
    return JsonResponse({'ok': True, 'id': customer.id, 'name': full_name})

@login_required
def invoice_detail(request, pk):
    invoice = get_object_or_404(
        Invoice.objects.select_related('customer')
                       .prefetch_related('details__product'),
        pk=pk
    )
    return render(request, 'billing/invoice_detail.html', {'invoice': invoice})


@login_required
def invoice_delete(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        invoice_id = invoice.id
        invoice.delete()
        messages.success(request, f'¡Factura #{invoice_id} eliminada!')
        return redirect('billing:invoice_list')
    return render(request, 'billing/invoice_confirm_delete.html', {'object': invoice})


@login_required
def invoice_annul(request, pk):
    """Anula una factura. Una factura anulada ya no puede recibir cobros (regla de negocio del módulo cobros)."""
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        if not invoice.is_active:
            messages.info(request, 'Esta factura ya se encuentra anulada.')
        else:
            invoice.is_active = False
            invoice.save(update_fields=['is_active'])
            messages.success(request, f'¡Factura #{invoice.id} anulada!')
        return redirect('billing:invoice_detail', pk=invoice.pk)
    return render(request, 'billing/invoice_confirm_annul.html', {'object': invoice})
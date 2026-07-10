# Sistema de Ventas y Facturación + Módulo de Compras

Proyecto académico de 4to Semestre — POO con Python + Django.
Sistema web de gestión de ventas, facturación e inventario para una empresa ficticia ("TecnoStock S.A."), con un módulo adicional de compras a proveedores.

## Descripción general

El sistema permite:

- Administrar **marcas**, **grupos de producto**, **proveedores** y **productos**.
- Registrar **clientes** y emitir **facturas** con detalle de productos, calculando IVA (15%) y total automáticamente.
- Registrar **compras** a proveedores (módulo `purchasing`), que reabastecen el stock automáticamente y calculan IVA y total igual que una factura, pero del lado de la adquisición.
- Exportar listados de productos y clientes a **Excel** y **PDF**.
- Autenticación de usuarios (login, registro, logout) y panel de administración de Django.

## Tecnologías

- Python 3.13
- Django 6.0.6
- Base de datos SQLite (`dba1.sqlite3`)
- Bootstrap 5 (vía CDN) para la interfaz
- `openpyxl` y `reportlab` para exportar a Excel/PDF
- `Pillow` para el manejo de imágenes (foto de producto)

## Estructura del proyecto

```
Practicas de POO bases de datos/
├── config/                # Configuración del proyecto Django (settings, urls, wsgi/asgi)
├── billing/                # App principal: ventas, facturación, catálogo
│   ├── models.py           # Brand, ProductGroup, Supplier, Product,
│   │                        # Customer, CustomerProfile, Invoice, InvoiceDetail
│   ├── views.py             # Vistas FBV y CBV
│   ├── forms.py             # Formularios y formsets
│   ├── admin.py
│   ├── urls.py
│   └── templates/billing/   # Templates de la app (incluye base.html, template madre)
├── purchasing/             # App de compras (reutiliza Supplier y Product de billing)
│   ├── models.py           # Purchase, PurchaseDetail
│   ├── views.py
│   ├── forms.py
│   ├── admin.py
│   ├── urls.py
│   └── templates/purchasing/
├── shared/                 # Código reutilizable que no pertenece a una sola app
│   └── mixins.py            # ExportMixin (exportar listados a Excel/PDF)
├── templates/registration/ # Templates de autenticación (login, signup)
├── media/                  # Fotos de productos subidas por el usuario
├── static/                 # Archivos estáticos
├── manage.py
└── requirements.txt
```

## Instalación y puesta en marcha

```powershell
# 1. Crear y activar el entorno virtual
python -m venv ent_sales_a1
.\ent_sales_a1\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Aplicar migraciones
python manage.py migrate

# 4. Crear un usuario administrador
python manage.py createsuperuser

# 5. Levantar el servidor de desarrollo
python manage.py runserver
```

Luego abre `http://127.0.0.1:8000/` en el navegador. El panel de administración está en `http://127.0.0.1:8000/admin/`.

## Funcionalidades por módulo

### `billing` (Ventas)

| Entidad | CRUD | Notas |
|---|---|---|
| Marca (`Brand`) | Sí (FBV) | |
| Grupo de Producto (`ProductGroup`) | Sí (CBV) | |
| Proveedor (`Supplier`) | Sí (CBV) | Reutilizado por `purchasing` |
| Producto (`Product`) | Sí (CBV) | Filtros, paginación, exportación, foto |
| Cliente (`Customer`) | Sí (CBV) | Filtros, exportación, perfil extendido (`CustomerProfile`) vía admin |
| Factura (`Invoice` + `InvoiceDetail`) | Sí (FBV) | Formset de detalle, cálculo de IVA y total |

### `purchasing` (Compras)

| Funcionalidad | Descripción |
|---|---|
| Registro de compras (`Purchase` + `PurchaseDetail`) | Cabecera + detalle con formset, igual patrón que `Invoice` |
| Reutilización de modelos | `Purchase.supplier` → `billing.Supplier`; `PurchaseDetail.product` → `billing.Product` |
| Actualización de stock | Al confirmar una compra, el stock de cada producto se incrementa con `F('stock') + cantidad` |
| Validación de duplicados | `UniqueConstraint` en `(supplier, document_number)`: no se puede repetir el número de factura del mismo proveedor |
| Filtros | Por proveedor, rango de fechas (`__range`) y año (`__year`) |
| Reporte | Costo promedio de compra por producto (`values()` + `annotate(Avg('unit_cost'))`) |

### ¿Cómo `purchasing` reutiliza `billing`?

`purchasing/models.py` no duplica ningún modelo: importa directamente `Supplier` y `Product` desde `billing`:

```python
from billing.models import Supplier, Product

class Purchase(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='purchases')
    ...

class PurchaseDetail(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='purchase_details')
    ...
```

Esto significa que el mismo catálogo de productos y la misma lista de proveedores se usan tanto para vender (`Invoice`) como para comprar (`Purchase`): una sola fuente de verdad, sin tablas repetidas. `Product` queda en el centro: las ventas le restan visibilidad de stock indirectamente (no lo descuentan automáticamente en este proyecto) y las compras sí lo reabastecen mediante `F('stock') + cantidad`.

## Idioma

Toda la interfaz (títulos, formularios, mensajes, tablas) está en español. La configuración usa `LANGUAGE_CODE = 'es-ec'`, por lo que los textos integrados de Django (panel admin, validadores de contraseña, etc.) también se muestran en español automáticamente.

## Comandos útiles

| Comando | Qué hace |
|---|---|
| `python manage.py runserver` | Inicia el servidor de desarrollo |
| `python manage.py makemigrations` | Genera migraciones a partir de cambios en los modelos |
| `python manage.py migrate` | Aplica las migraciones a la base de datos |
| `python manage.py createsuperuser` | Crea un usuario administrador |
| `python manage.py shell` | Abre una consola interactiva con el ORM cargado |
| `python manage.py check` | Verifica que el proyecto no tenga errores de configuración |

Para más detalle sobre cómo consultar y manipular datos desde el shell, ver `ORM_CODIGOS.txt`.

from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission


class Command(BaseCommand):
    help = 'Crea los roles base del sistema con sus permisos'

    def handle(self, *args, **options):
        # Rol: Administrador — acceso total
        admin_group, _ = Group.objects.get_or_create(name='Administrador')
        admin_group.permissions.set(Permission.objects.all())
        self.stdout.write(self.style.SUCCESS('OK Rol Administrador creado/actualizado'))

        # Rol: Vendedor — facturación y clientes
        vendedor_group, _ = Group.objects.get_or_create(name='Vendedor')
        vendedor_perms = Permission.objects.filter(
            content_type__app_label='billing',
            codename__in=[
                'view_brand', 'view_productgroup', 'view_supplier',
                'view_product',
                'view_customer', 'add_customer', 'change_customer',
                'view_invoice', 'add_invoice', 'change_invoice', 'delete_invoice',
                'view_invoicedetail', 'add_invoicedetail',
                'change_invoicedetail', 'delete_invoicedetail',
            ]
        )
        vendedor_group.permissions.set(vendedor_perms)
        self.stdout.write(self.style.SUCCESS('OK Rol Vendedor creado/actualizado'))

        # Rol: Bodeguero — compras y proveedores
        bodeguero_group, _ = Group.objects.get_or_create(name='Bodeguero')
        bodeguero_perms = Permission.objects.filter(
            content_type__app_label__in=['billing', 'purchasing'],
            codename__in=[
                'view_supplier', 'add_supplier', 'change_supplier',
                'view_product', 'change_product',
                'view_purchase', 'add_purchase', 'change_purchase', 'delete_purchase',
                'view_purchasedetail', 'add_purchasedetail',
                'change_purchasedetail', 'delete_purchasedetail',
            ]
        )
        bodeguero_group.permissions.set(bodeguero_perms)
        self.stdout.write(self.style.SUCCESS('OK Rol Bodeguero creado/actualizado'))

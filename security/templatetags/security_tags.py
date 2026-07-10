from django import template
from security.permission_utils import permission_description

register = template.Library()


@register.filter(name='has_group')
def has_group(user, group_name):
    return user.groups.filter(name=group_name).exists()


@register.filter(name='permiso_descripcion')
def permiso_descripcion(permission):
    return permission_description(permission)

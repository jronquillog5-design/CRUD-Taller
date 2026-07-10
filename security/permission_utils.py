ACTION_VERBS_ES = {
    'add': 'agregar',
    'change': 'editar',
    'delete': 'eliminar',
    'view': 'ver',
}


def permission_action_verb(codename):
    """Traduce la acción de un codename (add/change/delete/view) al español."""
    action = codename.split('_', 1)[0]
    return ACTION_VERBS_ES.get(action, action)


def permission_description(permission):
    """Descripción del permiso en español, ej. 'Puede agregar producto'."""
    verb = permission_action_verb(permission.codename)
    return f'Puede {verb} {permission.content_type.name}'

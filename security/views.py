from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.models import User, Group, Permission
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, UpdateView, DeleteView, ListView, TemplateView, View
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator
from shared.mixins import GroupRequiredMixin
from .forms import UserRegisterForm, UserUpdateForm, GroupForm, PermissionForm, PendingApprovalAuthForm
from .permission_utils import permission_action_verb


class AdminOnlyMixin(GroupRequiredMixin):
    group_required = ['Administrador']


class RegisterView(CreateView):
    form_class = UserRegisterForm
    template_name = 'security/register.html'
    success_url = reverse_lazy('security:login')


class SecurityLoginView(LoginView):
    template_name = 'security/login.html'
    form_class = PendingApprovalAuthForm


class SecurityLogoutView(LogoutView):
    next_page = reverse_lazy('security:login')


# === USUARIOS ===
class UserListView(AdminOnlyMixin, ListView):
    model = User
    template_name = 'security/user_list.html'
    context_object_name = 'users'
    ordering = ['username']


class UserUpdateView(AdminOnlyMixin, UpdateView):
    model = User
    form_class = UserUpdateForm
    template_name = 'security/user_form.html'
    success_url = reverse_lazy('security:user_list')


class UserDeleteView(AdminOnlyMixin, DeleteView):
    model = User
    template_name = 'security/confirm_delete.html'
    success_url = reverse_lazy('security:user_list')


class UserToggleActiveView(AdminOnlyMixin, View):
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        user.is_active = not user.is_active
        user.save()
        accion = 'activado' if user.is_active else 'desactivado'
        messages.success(request, f'Usuario "{user.username}" {accion} correctamente.')
        return redirect('security:user_list')


# === ROLES (GRUPOS) ===
class GroupListView(AdminOnlyMixin, ListView):
    model = Group
    template_name = 'security/group_list.html'
    context_object_name = 'groups'


class GroupCreateView(AdminOnlyMixin, CreateView):
    model = Group
    form_class = GroupForm
    template_name = 'security/group_form.html'
    success_url = reverse_lazy('security:group_list')


class GroupUpdateView(AdminOnlyMixin, UpdateView):
    model = Group
    form_class = GroupForm
    template_name = 'security/group_form.html'
    success_url = reverse_lazy('security:group_list')


class GroupDeleteView(AdminOnlyMixin, DeleteView):
    model = Group
    template_name = 'security/confirm_delete.html'
    success_url = reverse_lazy('security:group_list')


# === PERMISOS ===
class PermissionListView(AdminOnlyMixin, ListView):
    model = Permission
    template_name = 'security/permission_list.html'
    context_object_name = 'permissions'
    paginate_by = 30

    def get_queryset(self):
        qs = super().get_queryset().select_related('content_type')
        app = self.request.GET.get('app')
        if app:
            qs = qs.filter(content_type__app_label=app)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['app_labels'] = (
            Permission.objects.values_list('content_type__app_label', flat=True)
            .distinct().order_by('content_type__app_label')
        )
        return context


class PermissionCreateView(AdminOnlyMixin, CreateView):
    model = Permission
    form_class = PermissionForm
    template_name = 'security/permission_form.html'
    success_url = reverse_lazy('security:permission_list')


class PermissionUpdateView(AdminOnlyMixin, UpdateView):
    model = Permission
    form_class = PermissionForm
    template_name = 'security/permission_form.html'
    success_url = reverse_lazy('security:permission_list')


class PermissionDeleteView(AdminOnlyMixin, DeleteView):
    model = Permission
    template_name = 'security/confirm_delete.html'
    success_url = reverse_lazy('security:permission_list')


# === MATRIZ DE ROLES Y PERMISOS ===

# Apps de negocio a mostrar en la matriz. Se excluyen admin/contenttypes/sessions
# porque sus permisos son internos de Django y no aportan valor al asignar roles.
MATRIX_APPS = ['billing', 'purchasing', 'auth']
ACTION_ORDER = ['agregar', 'ver', 'editar', 'eliminar']


class RolePermissionMatrixView(AdminOnlyMixin, TemplateView):
    template_name = 'security/permission_matrix.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        permissions = (
            Permission.objects
            .filter(content_type__app_label__in=MATRIX_APPS)
            .select_related('content_type')
        )

        modules_by_key = {}
        for perm in permissions:
            ct = perm.content_type
            key = (ct.app_label, ct.model)
            module = modules_by_key.setdefault(key, {
                'label': ct.name[:1].upper() + ct.name[1:],
                'app_label': ct.app_label,
                'perms_by_action': {},
            })
            module['perms_by_action'][permission_action_verb(perm.codename)] = perm

        module_list = []
        for key in sorted(modules_by_key, key=lambda k: modules_by_key[k]['label']):
            module = modules_by_key[key]
            actions = [
                {'code': action, 'label': action.capitalize(), 'permission': module['perms_by_action'][action]}
                for action in ACTION_ORDER if action in module['perms_by_action']
            ]
            if actions:
                module_list.append({
                    'label': module['label'],
                    'app_label': module['app_label'],
                    'actions': actions,
                })

        total_permissions = sum(len(m['actions']) for m in module_list)

        groups = Group.objects.prefetch_related('permissions').order_by('name')
        rows = []
        for group in groups:
            granted_ids = {p.id for p in group.permissions.all()}
            cells = []
            granted_count = 0
            for module_index, module in enumerate(module_list):
                for action in module['actions']:
                    checked = action['permission'].id in granted_ids
                    if checked:
                        granted_count += 1
                    cells.append({
                        'permission_id': action['permission'].id,
                        'codename': action['permission'].codename,
                        'checked': checked,
                        'module_index': module_index,
                    })
            rows.append({
                'group': group,
                'cells': cells,
                'granted_count': granted_count,
            })

        context.update({
            'modules': module_list,
            'rows': rows,
            'total_permissions': total_permissions,
        })
        return context


@method_decorator(require_POST, name='dispatch')
class PermissionMatrixToggleView(AdminOnlyMixin, View):
    def post(self, request, *args, **kwargs):
        group = get_object_or_404(Group, pk=request.POST.get('group_id'))
        permission = get_object_or_404(Permission, pk=request.POST.get('permission_id'))
        checked = request.POST.get('checked') == 'true'

        if checked:
            group.permissions.add(permission)
        else:
            group.permissions.remove(permission)

        return JsonResponse({'ok': True, 'granted_count': group.permissions.count()})

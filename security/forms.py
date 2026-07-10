from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User, Group, Permission
from django import forms
from .permission_utils import permission_description


class UserRegisterForm(UserCreationForm):
    role = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        label='Rol',
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email',
                  'password1', 'password2', 'role']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_active = False  # Requiere aprobación del administrador
        if commit:
            user.save()
            user.groups.add(self.cleaned_data['role'])
        return user


class PendingApprovalAuthForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        if not user.is_active:
            raise forms.ValidationError(
                'PENDIENTE|Tu cuenta está pendiente de aprobación. '
                'Un administrador debe activar tu acceso antes de que puedas ingresar.',
                code='inactive',
            )


class UserUpdateForm(forms.ModelForm):
    groups = forms.ModelMultipleChoiceField(
        queryset=Group.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        label='Roles',
        required=False
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email',
                  'is_active', 'is_staff', 'groups']


class PermissionMultipleChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return f'{obj.content_type} | {permission_description(obj)}'


class GroupForm(forms.ModelForm):
    permissions = PermissionMultipleChoiceField(
        queryset=Permission.objects.select_related('content_type').all(),
        widget=forms.CheckboxSelectMultiple,
        label='Permisos',
        required=False
    )

    class Meta:
        model = Group
        fields = ['name', 'permissions']


class PermissionForm(forms.ModelForm):
    class Meta:
        model = Permission
        fields = ['name', 'codename', 'content_type']
        widgets = {
            'content_type': forms.Select(attrs={'class': 'form-select'}),
        }

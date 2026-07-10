from django.http import HttpResponse, HttpResponseForbidden
from django.contrib.auth.mixins import LoginRequiredMixin
import openpyxl
from openpyxl.styles import Font
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet


class StaffRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden("Acceso restringido al personal.")
        return super().dispatch(request, *args, **kwargs)


class GroupRequiredMixin(LoginRequiredMixin):
    group_required = []

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_superuser and not request.user.groups.filter(name__in=self.group_required).exists():
            return HttpResponseForbidden("No tienes permisos para esta sección.")
        return super().dispatch(request, *args, **kwargs)


class ExportMixin:
    """
    Mixin reutilizable para exportar cualquier listado a PDF o Excel.
    La vista que lo use debe implementar:
      - get_export_queryset(request) -> queryset
      - get_export_headers() -> lista de strings
      - get_export_row(obj) -> lista de valores por fila
      - export_title -> título del documento (str)
      - export_filename -> nombre base del archivo sin extensión (str)
    """

    export_title = "Listado"
    export_filename = "export"

    def get_export_queryset(self, request):
        raise NotImplementedError("Implementa get_export_queryset()")

    def get_export_headers(self):
        raise NotImplementedError("Implementa get_export_headers()")

    def get_export_row(self, obj):
        raise NotImplementedError("Implementa get_export_row()")

    def export_excel(self, request):
        queryset = self.get_export_queryset(request)
        headers = self.get_export_headers()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = self.export_title

        ws.append(headers)
        for col in range(1, len(headers) + 1):
            ws.cell(row=1, column=col).font = Font(bold=True)

        for obj in queryset:
            ws.append(self.get_export_row(obj))

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{self.export_filename}.xlsx"'
        wb.save(response)
        return response

    def export_pdf(self, request):
        queryset = self.get_export_queryset(request)
        headers = self.get_export_headers()

        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{self.export_filename}.pdf"'

        doc = SimpleDocTemplate(response, pagesize=landscape(letter))
        styles = getSampleStyleSheet()
        elements = [Paragraph(self.export_title, styles['Title'])]

        data = [headers]
        for obj in queryset:
            data.append([str(x) for x in self.get_export_row(obj)])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#212529')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f2f2')]),
        ]))
        elements.append(table)
        doc.build(elements)
        return response
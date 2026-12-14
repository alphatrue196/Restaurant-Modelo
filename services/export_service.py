import os
from datetime import datetime
from typing import Any, Dict, List, Optional
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils.paths import EXPORTS_DIR


def export_sales_to_excel(history_data: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
    """
    Exports sales history records to a professionally formatted Microsoft Excel (.xlsx) workbook.
    Includes styled headers, currency formatting, auto-adjusted columns, and grand total.
    """
    now = datetime.now()
    if not filename:
        filename = f"reporte_ventas_{now.strftime('%Y%m%d_%H%M%S')}.xlsx"

    filepath = os.path.join(EXPORTS_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Historial de Ventas"
    ws.views.sheetView[0].showGridLines = True

    # Color definitions (Dark slate & Flame accent)
    HEADER_FILL = PatternFill(start_color="1C1E24", end_color="1C1E24", fill_type="solid")
    ACCENT_FILL = PatternFill(start_color="FF7A00", end_color="FF7A00", fill_type="solid")
    SUMMARY_FILL = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    BORDER_SIDE = Side(border_style="thin", color="CBD5E1")
    CELL_BORDER = Border(left=BORDER_SIDE, right=BORDER_SIDE, top=BORDER_SIDE, bottom=BORDER_SIDE)

    FONT_TITLE = Font(name="Segoe UI", size=16, bold=True, color="FF7A00")
    FONT_SUBTITLE = Font(name="Segoe UI", size=10, italic=True, color="64748B")
    FONT_HEADER = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    FONT_DATA = Font(name="Segoe UI", size=10, color="0F172A")
    FONT_BOLD = Font(name="Segoe UI", size=11, bold=True, color="0F172A")

    # 1. Company and Report Header
    ws["A1"] = "EL BRASERO CRIOLLO - SISTEMA DE GESTIÓN"
    ws["A1"].font = FONT_TITLE
    ws["A2"] = f"Reporte de Facturación y Comprobantes Emitidos | Generado: {now.strftime('%d/%m/%Y %H:%M:%S')}"
    ws["A2"].font = FONT_SUBTITLE

    # 2. Table Headers
    headers = [
        "Comprobante",
        "Mesa",
        "Tipo",
        "Método de Pago",
        "Monto Total (S/.)",
        "Monto Recibido (S/.)",
        "Vuelto (S/.)",
        "Cajero(a)",
        "Fecha y Hora",
        "Ref. Pedido",
    ]

    header_row_idx = 4
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=header_row_idx, column=col_idx, value=header)
        cell.fill = HEADER_FILL
        cell.font = FONT_HEADER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER

    ws.row_dimensions[header_row_idx].height = 26

    # 3. Data Rows
    current_row = 5
    total_sales = 0.0

    for item in history_data:
        monto = float(item.get("monto_total") or 0.0)
        recibido = float(item.get("monto_recibido") or 0.0)
        vuelto = float(item.get("vuelto") or 0.0)
        total_sales += monto

        fecha_val = str(item.get("fecha_pago") or "")

        row_values = [
            item.get("numero_comprobante", ""),
            item.get("mesa_numero") or "Directa",
            item.get("tipo_comprobante", ""),
            item.get("metodo_pago", ""),
            monto,
            recibido,
            vuelto,
            item.get("cajero_nombre", ""),
            fecha_val,
            item.get("pedido_codigo", ""),
        ]

        for col_idx, val in enumerate(row_values, start=1):
            cell = ws.cell(row=current_row, column=col_idx, value=val)
            cell.font = FONT_DATA
            cell.border = CELL_BORDER

            # Number formatting for currency
            if col_idx in (5, 6, 7):
                cell.number_format = '"S/ "#,##0.00'
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx in (1, 2, 3, 4, 9, 10):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

        ws.row_dimensions[current_row].height = 20
        current_row += 1

    # 4. Summary Row
    ws.cell(row=current_row, column=1, value="TOTAL GENERAL").font = FONT_BOLD
    ws.cell(row=current_row, column=1).alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=current_row, column=1).fill = SUMMARY_FILL

    for c in range(2, 5):
        cell = ws.cell(row=current_row, column=c, value="")
        cell.fill = SUMMARY_FILL
        cell.border = CELL_BORDER

    # Total Sum Cell
    total_cell = ws.cell(row=current_row, column=5, value=total_sales)
    total_cell.font = Font(name="Segoe UI", size=12, bold=True, color="059669")
    total_cell.number_format = '"S/ "#,##0.00'
    total_cell.alignment = Alignment(horizontal="right", vertical="center")
    total_cell.fill = SUMMARY_FILL
    total_cell.border = CELL_BORDER

    for c in range(6, len(headers) + 1):
        cell = ws.cell(row=current_row, column=c, value="")
        cell.fill = SUMMARY_FILL
        cell.border = CELL_BORDER

    ws.row_dimensions[current_row].height = 24

    # 5. Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len and cell.row > 2:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 13)

    wb.save(filepath)
    return filepath


def export_sales_to_pdf(history_data: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
    """
    Exports sales history records to a high-quality PDF report formatted in landscape orientation.
    """
    now = datetime.now()
    if not filename:
        filename = f"reporte_ventas_{now.strftime('%Y%m%d_%H%M%S')}.pdf"

    filepath = os.path.join(EXPORTS_DIR, filename)

    # Use landscape letter for wide tables
    doc = SimpleDocTemplate(
        filepath,
        pagesize=landscape(letter),
        leftMargin=30,
        rightMargin=30,
        topMargin=30,
        bottomMargin=30,
    )

    story = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=colors.HexColor("#FF7A00"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        textColor=colors.HexColor("#64748B"),
        spaceAfter=14,
    )
    cell_style = ParagraphStyle(
        "CellNormal",
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#1E293B"),
        leading=11,
    )
    cell_bold_style = ParagraphStyle(
        "CellBold",
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=colors.HexColor("#0F172A"),
        leading=11,
    )
    header_style = ParagraphStyle(
        "HeaderCell",
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=colors.white,
        leading=11,
        alignment=1,  # Center
    )

    # Titles
    story.append(Paragraph("POLLERÍA & RESTAURANTE EL BRASERO CRIOLLO", title_style))
    story.append(
        Paragraph(
            f"<b>Reporte Oficial de Ventas y Comprobantes</b> | Generado el {now.strftime('%d/%m/%Y a las %H:%M:%S')} | Total Registros: {len(history_data)}",
            subtitle_style,
        )
    )

    # Table data preparation
    table_headers = [
        Paragraph("<b>Comprobante</b>", header_style),
        Paragraph("<b>Mesa</b>", header_style),
        Paragraph("<b>Tipo</b>", header_style),
        Paragraph("<b>Método</b>", header_style),
        Paragraph("<b>Total S/.</b>", header_style),
        Paragraph("<b>Recibido</b>", header_style),
        Paragraph("<b>Vuelto</b>", header_style),
        Paragraph("<b>Cajero(a)</b>", header_style),
        Paragraph("<b>Fecha y Hora</b>", header_style),
    ]

    table_data = [table_headers]
    total_sales = 0.0

    for item in history_data:
        monto = float(item.get("monto_total") or 0.0)
        recibido = float(item.get("monto_recibido") or 0.0)
        vuelto = float(item.get("vuelto") or 0.0)
        total_sales += monto

        table_data.append(
            [
                Paragraph(item.get("numero_comprobante", ""), cell_bold_style),
                Paragraph(item.get("mesa_numero") or "Directa", cell_style),
                Paragraph(item.get("tipo_comprobante", ""), cell_style),
                Paragraph(item.get("metodo_pago", ""), cell_style),
                Paragraph(f"S/ {monto:.2f}", cell_bold_style),
                Paragraph(f"S/ {recibido:.2f}", cell_style),
                Paragraph(f"S/ {vuelto:.2f}", cell_style),
                Paragraph(item.get("cajero_nombre", ""), cell_style),
                Paragraph(str(item.get("fecha_pago", "")), cell_style),
            ]
        )

    # Summary row
    table_data.append(
        [
            Paragraph("<b>TOTAL RECAUDADO</b>", cell_bold_style),
            "",
            "",
            "",
            Paragraph(f"<b>S/ {total_sales:.2f}</b>", cell_bold_style),
            "",
            "",
            "",
            "",
        ]
    )

    col_widths = [90, 70, 70, 80, 80, 75, 65, 100, 100]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)

    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E2026")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
                ("SPAN", (0, -1), (3, -1)),
                ("SPAN", (5, -1), (-1, -1)),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )

    story.append(t)
    story.append(Spacer(1, 15))
    story.append(
        Paragraph(
            "<i>Documento generado automáticamente por el Sistema de Gestión de Restaurantes y Pollerías El Brasero Criollo.</i>",
            ParagraphStyle("FooterNote", fontName="Helvetica-Oblique", fontSize=8, textColor=colors.gray),
        )
    )

    doc.build(story)
    return filepath


def open_file_in_system(filepath: str):
    """Opens a file with default OS application on Windows."""
    try:
        os.startfile(filepath)
    except Exception as ex:
        print(f"No se pudo abrir el archivo automáticamente: {ex}")

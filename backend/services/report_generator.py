"""Report generation service for PDF and Excel."""
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.chart import BarChart, Reference
from datetime import datetime
import io
import os
from typing import List, Dict
from sqlalchemy.orm import Session
from ..database.models import Request, Detection, Statistics


class ReportGenerator:
    """Service for generating PDF and Excel reports."""
    
    def __init__(self, output_dir: str = "reports"):
        """
        Initialize report generator.
        
        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def generate_pdf_report(self, db: Session, start_date: datetime = None, end_date: datetime = None) -> str:
        """
        Generate PDF report with statistics and detections.
        
        Args:
            db: Database session
            start_date: Start date filter (optional)
            end_date: End date filter (optional)
            
        Returns:
            Path to generated PDF file
        """
        # Query requests
        query = db.query(Request)
        if start_date:
            query = query.filter(Request.timestamp >= start_date)
        if end_date:
            query = query.filter(Request.timestamp <= end_date)
        
        requests = query.order_by(Request.timestamp.desc()).all()
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ship_monitoring_report_{timestamp}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        
        # Create PDF document
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a5490'),
            spaceAfter=30,
            alignment=1  # Center
        )
        story.append(Paragraph("Отчет по мониторингу судов", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Date range
        start_str = start_date.strftime('%d.%m.%Y') if start_date else 'Все время'
        end_str = end_date.strftime('%d.%m.%Y') if end_date else datetime.now().strftime('%d.%m.%Y')
        date_text = f"Период: {start_str} - {end_str}"
        story.append(Paragraph(date_text, styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # Statistics summary
        total_requests = len(requests)
        total_ships = sum(r.total_ships for r in requests)
        avg_confidence = sum(r.avg_confidence for r in requests) / total_requests if total_requests > 0 else 0
        
        stats_data = [
            ['Метрика', 'Значение'],
            ['Всего запросов', str(total_requests)],
            ['Всего обнаружено судов', str(total_ships)],
            ['Средняя уверенность', f"{avg_confidence:.2%}"],
            ['Среднее судов на запрос', f"{total_ships/total_requests:.2f}" if total_requests > 0 else "0"]
        ]
        
        stats_table = Table(stats_data, colWidths=[3*inch, 2*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472c4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(Paragraph("Общая статистика", styles['Heading2']))
        story.append(Spacer(1, 0.1*inch))
        story.append(stats_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Recent requests table
        if requests:
            story.append(Paragraph("Последние запросы", styles['Heading2']))
            story.append(Spacer(1, 0.1*inch))
            
            requests_data = [['Дата/Время', 'Тип', 'Файл', 'Судов', 'Уверенность']]
            for req in requests[:20]:  # Last 20 requests
                requests_data.append([
                    req.timestamp.strftime('%d.%m.%Y %H:%M'),
                    req.request_type,
                    req.filename or '-',
                    str(req.total_ships),
                    f"{req.avg_confidence:.2%}"
                ])
            
            requests_table = Table(requests_data, colWidths=[1.5*inch, 0.8*inch, 1.5*inch, 0.7*inch, 0.8*inch])
            requests_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472c4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 9)
            ]))
            
            story.append(requests_table)

        # Стримы: кадры с судами (скрины + тайминг)
        stream_requests = [r for r in requests if r.request_type == "stream"]
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        results_dir = os.path.join(project_root, "data", "results")

        if stream_requests:
            story.append(Spacer(1, 0.3*inch))
            story.append(Paragraph("Стримы: кадры с обнаруженными судами", styles['Heading2']))
            story.append(Spacer(1, 0.15*inch))

            for req in stream_requests[:10]:
                dets = db.query(Detection).filter(
                    Detection.request_id == req.id,
                    Detection.ship_count > 0
                ).order_by(Detection.frame_number).limit(15).all()
                if not dets:
                    continue
                url_short = (req.filename or "-")[:60] + ("..." if (req.filename or "") and len(req.filename or "") > 60 else "")
                story.append(Paragraph(
                    f"Запрос #{req.id} — {req.timestamp.strftime('%d.%m.%Y %H:%M')} — {url_short}",
                    styles['Normal']
                ))
                story.append(Spacer(1, 0.1*inch))

                table_data = [["Кадр", "Судов в кадре", "Скрин"]]
                for d in dets:
                    img_path = os.path.join(results_dir, f"stream_{req.id}", f"frame_{d.frame_number}.jpg")
                    cell_content = f"Кадр {d.frame_number} | Судов: {d.ship_count}"
                    if os.path.isfile(img_path):
                        try:
                            img = RLImage(img_path, width=1.8*inch, height=1.0*inch)
                            table_data.append([str(d.frame_number), str(d.ship_count), img])
                        except Exception:
                            table_data.append([str(d.frame_number), str(d.ship_count), "—"])
                    else:
                        table_data.append([str(d.frame_number), str(d.ship_count), "—"])

                tbl = Table(table_data, colWidths=[0.8*inch, 1.2*inch, 1.8*inch])
                tbl.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472c4')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ]))
                story.append(tbl)
                story.append(Spacer(1, 0.2*inch))

        # Build PDF
        doc.build(story)
        return filepath
    
    def generate_excel_report(self, db: Session, start_date: datetime = None, end_date: datetime = None) -> str:
        """
        Generate Excel report with statistics and detections.
        
        Args:
            db: Database session
            start_date: Start date filter (optional)
            end_date: End date filter (optional)
            
        Returns:
            Path to generated Excel file
        """
        # Query requests
        query = db.query(Request)
        if start_date:
            query = query.filter(Request.timestamp >= start_date)
        if end_date:
            query = query.filter(Request.timestamp <= end_date)
        
        requests = query.order_by(Request.timestamp.desc()).all()
        
        # Create workbook
        wb = Workbook()
        
        # Sheet 1: Общая статистика
        ws_stats = wb.active
        ws_stats.title = "Общая статистика"
        
        # Headers
        headers = ['Метрика', 'Значение']
        ws_stats.append(headers)
        
        # Style headers
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        
        for cell in ws_stats[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Statistics
        total_requests = len(requests)
        total_ships = sum(r.total_ships for r in requests)
        avg_confidence = sum(r.avg_confidence for r in requests) / total_requests if total_requests > 0 else 0
        
        stats = [
            ['Всего запросов', total_requests],
            ['Всего обнаружено судов', total_ships],
            ['Средняя уверенность', round(avg_confidence, 4)],
            ['Среднее судов на запрос', round(total_ships/total_requests, 2) if total_requests > 0 else 0]
        ]
        
        for stat in stats:
            ws_stats.append(stat)
        
        # Adjust column widths
        ws_stats.column_dimensions['A'].width = 25
        ws_stats.column_dimensions['B'].width = 20
        
        # Sheet 2: Детекции по запросам
        ws_detections = wb.create_sheet("Детекции по запросам")
        
        headers = ['ID', 'Дата/Время', 'Тип', 'Файл', 'Количество судов', 'Средняя уверенность', 'Статус']
        ws_detections.append(headers)
        
        # Style headers
        for cell in ws_detections[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Add request data
        for req in requests:
            ws_detections.append([
                req.id,
                req.timestamp.strftime('%d.%m.%Y %H:%M:%S'),
                req.request_type,
                req.filename or '-',
                req.total_ships,
                round(req.avg_confidence, 4),
                req.status
            ])
        
        # Adjust column widths
        column_widths = [8, 20, 10, 30, 18, 18, 12]
        for i, width in enumerate(column_widths, 1):
            ws_detections.column_dimensions[chr(64 + i)].width = width
        
        # Sheet 3: Временная статистика
        ws_temporal = wb.create_sheet("Временная статистика")
        
        # Group by date
        from collections import defaultdict
        daily_stats = defaultdict(lambda: {'requests': 0, 'ships': 0, 'confidences': []})
        
        for req in requests:
            date_key = req.timestamp.date()
            daily_stats[date_key]['requests'] += 1
            daily_stats[date_key]['ships'] += req.total_ships
            if req.avg_confidence > 0:
                daily_stats[date_key]['confidences'].append(req.avg_confidence)
        
        headers = ['Дата', 'Запросов', 'Обнаружено судов', 'Средняя уверенность']
        ws_temporal.append(headers)
        
        # Style headers
        for cell in ws_temporal[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Add daily data
        for date in sorted(daily_stats.keys(), reverse=True):
            stats = daily_stats[date]
            avg_conf = sum(stats['confidences']) / len(stats['confidences']) if stats['confidences'] else 0
            ws_temporal.append([
                date.strftime('%d.%m.%Y'),
                stats['requests'],
                stats['ships'],
                round(avg_conf, 4)
            ])
        
        # Adjust column widths
        ws_temporal.column_dimensions['A'].width = 15
        ws_temporal.column_dimensions['B'].width = 12
        ws_temporal.column_dimensions['C'].width = 18
        ws_temporal.column_dimensions['D'].width = 20

        # Sheet 4: Стримы — кадры с судами
        stream_requests = [r for r in requests if r.request_type == "stream"]
        if stream_requests:
            ws_streams = wb.create_sheet("Стримы - кадры с судами")
            headers = ['ID запроса', 'URL / дата', 'Номер кадра', 'Судов в кадре', 'Файл скрина']
            ws_streams.append(headers)
            for cell in ws_streams[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

            project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            results_dir = os.path.join(project_root, "data", "results")

            for req in stream_requests:
                dets = db.query(Detection).filter(
                    Detection.request_id == req.id,
                    Detection.ship_count > 0
                ).order_by(Detection.frame_number).all()
                url_short = (req.filename or "-")[:80]
                for d in dets:
                    rel_path = f"stream_{req.id}/frame_{d.frame_number}.jpg"
                    full_path = os.path.join(results_dir, f"stream_{req.id}", f"frame_{d.frame_number}.jpg")
                    file_note = rel_path if os.path.isfile(full_path) else "—"
                    ws_streams.append([
                        req.id,
                        url_short + " | " + req.timestamp.strftime('%d.%m.%Y %H:%M'),
                        d.frame_number,
                        d.ship_count,
                        file_note
                    ])

            ws_streams.column_dimensions['A'].width = 12
            ws_streams.column_dimensions['B'].width = 50
            ws_streams.column_dimensions['C'].width = 14
            ws_streams.column_dimensions['D'].width = 14
            ws_streams.column_dimensions['E'].width = 35
        
        # Save file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ship_monitoring_report_{timestamp}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        wb.save(filepath)
        
        return filepath

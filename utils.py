"""
JAD PRINTING SHOP - Utility Functions
PDF generation (ReportLab), email sending, SMS placeholder, and helpers.
"""

import os
import io
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT


# ═══════════════════════════════════════════════════════════════════════════
# PDF GENERATION
# ═══════════════════════════════════════════════════════════════════════════

# Brand colors
PRIMARY = HexColor('#1e3a5f')
ACCENT = HexColor('#FF6B35')
LIGHT_BG = HexColor('#f8f9fa')
WHITE = HexColor('#ffffff')
DARK_TEXT = HexColor('#2c3e50')


def generate_quotation_pdf(quotation, items, customer):
    """Generate a professional PDF quotation. Returns bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            topMargin=30*mm, bottomMargin=25*mm,
                            leftMargin=20*mm, rightMargin=20*mm)

    styles = getSampleStyleSheet()
    elements = []

    # Custom styles
    title_style = ParagraphStyle('Title', parent=styles['Heading1'],
                                 fontSize=22, textColor=PRIMARY,
                                 spaceAfter=5, alignment=TA_LEFT)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
                                     fontSize=10, textColor=DARK_TEXT, spaceAfter=3)
    header_style = ParagraphStyle('Header', parent=styles['Heading2'],
                                   fontSize=13, textColor=PRIMARY,
                                   spaceBefore=15, spaceAfter=8)
    normal_style = ParagraphStyle('NormalCustom', parent=styles['Normal'],
                                   fontSize=10, textColor=DARK_TEXT)
    right_style = ParagraphStyle('Right', parent=styles['Normal'],
                                  fontSize=10, textColor=DARK_TEXT, alignment=TA_RIGHT)

    # ── Header ──
    elements.append(Paragraph("JAD PRINTING SHOP", title_style))
    elements.append(Paragraph("Professional Printing Services • Est. 2012", subtitle_style))
    elements.append(Paragraph("Philippines", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=2, color=ACCENT, spaceAfter=15))

    # ── Quotation Details ──
    elements.append(Paragraph("QUOTATION", ParagraphStyle(
        'QuoteTitle', parent=styles['Heading1'], fontSize=18,
        textColor=ACCENT, alignment=TA_CENTER, spaceBefore=5, spaceAfter=15
    )))

    # Info table
    info_data = [
        [Paragraph(f"<b>Quote #:</b> {quotation.quote_number}", normal_style),
         Paragraph(f"<b>Date:</b> {quotation.created_at.strftime('%B %d, %Y')}", right_style)],
        [Paragraph(f"<b>Customer:</b> {customer.name if customer else 'Walk-in'}", normal_style),
         Paragraph(f"<b>Valid Until:</b> {quotation.valid_until.strftime('%B %d, %Y') if quotation.valid_until else 'N/A'}", right_style)],
    ]
    if customer and customer.phone:
        info_data.append([
            Paragraph(f"<b>Phone:</b> {customer.phone}", normal_style),
            Paragraph(f"<b>Status:</b> {quotation.status}", right_style)
        ])

    info_table = Table(info_data, colWidths=[doc.width/2]*2)
    info_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 15))

    # Rush / Design flags
    flags = []
    if quotation.is_rush:
        flags.append("⚡ RUSH JOB")
    if quotation.design_premium and quotation.design_premium > 0:
        flags.append(f"🎨 Design Premium: ₱{quotation.design_premium:,.2f}")
    if flags:
        elements.append(Paragraph(" | ".join(flags), ParagraphStyle(
            'Flags', parent=normal_style, textColor=ACCENT, fontSize=11, spaceBefore=5, spaceAfter=10
        )))

    # ── Items Table ──
    elements.append(Paragraph("Items / Services", header_style))

    table_data = [
        [Paragraph("<b>#</b>", normal_style),
         Paragraph("<b>Description</b>", normal_style),
         Paragraph("<b>Qty</b>", normal_style),
         Paragraph("<b>Unit Price</b>", normal_style),
         Paragraph("<b>Subtotal</b>", normal_style)]
    ]

    for i, item in enumerate(items, 1):
        table_data.append([
            Paragraph(str(i), normal_style),
            Paragraph(item.description or '', normal_style),
            Paragraph(str(item.quantity), normal_style),
            Paragraph(f"₱{item.unit_price:,.2f}", right_style),
            Paragraph(f"₱{item.subtotal:,.2f}", right_style),
        ])

    col_widths = [30, doc.width - 210, 50, 70, 70]
    items_table = Table(table_data, colWidths=col_widths, repeatRows=1)
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#dee2e6')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('ALIGN', (2, 0), (2, -1), 'CENTER'),
        ('ALIGN', (3, 0), (-1, -1), 'RIGHT'),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 10))

    # ── Totals ──
    items_total = sum(item.subtotal for item in items)
    totals_data = []
    totals_data.append(['', '', '', Paragraph("<b>Items Total:</b>", right_style),
                        Paragraph(f"₱{items_total:,.2f}", right_style)])
    if quotation.design_premium and quotation.design_premium > 0:
        totals_data.append(['', '', '', Paragraph("Design Premium:", right_style),
                            Paragraph(f"₱{quotation.design_premium:,.2f}", right_style)])
    if quotation.bulk_discount and quotation.bulk_discount > 0:
        totals_data.append(['', '', '', Paragraph("Bulk Discount:", right_style),
                            Paragraph(f"-₱{quotation.bulk_discount:,.2f}", right_style)])
    totals_data.append(['', '', '', Paragraph("<b>TOTAL:</b>", ParagraphStyle(
        'TotalLabel', parent=right_style, fontSize=12, textColor=PRIMARY)),
        Paragraph(f"<b>₱{quotation.total_amount:,.2f}</b>", ParagraphStyle(
            'TotalValue', parent=right_style, fontSize=12, textColor=ACCENT))])

    totals_table = Table(totals_data, colWidths=col_widths)
    totals_table.setStyle(TableStyle([
        ('LINEABOVE', (3, -1), (-1, -1), 1.5, PRIMARY),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(totals_table)

    # ── Notes ──
    if quotation.notes:
        elements.append(Spacer(1, 15))
        elements.append(Paragraph("Notes", header_style))
        elements.append(Paragraph(quotation.notes, normal_style))

    # ── Footer ──
    elements.append(Spacer(1, 30))
    elements.append(HRFlowable(width="100%", thickness=1, color=HexColor('#dee2e6'), spaceAfter=10))
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'],
                                   fontSize=8, textColor=HexColor('#6c757d'),
                                   alignment=TA_CENTER)
    elements.append(Paragraph("JAD PRINTING SHOP • Professional Printing Services Since 2012", footer_style))
    elements.append(Paragraph("Thank you for your business!", footer_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


# ═══════════════════════════════════════════════════════════════════════════
# NOTIFICATIONS
# ═══════════════════════════════════════════════════════════════════════════

def send_email(to_email, subject, body, smtp_config=None):
    """
    Send email notification via SMTP.
    smtp_config = {'host': '', 'port': 587, 'user': '', 'password': '', 'from': ''}
    Returns (success: bool, message: str)
    """
    if not smtp_config:
        return False, "SMTP not configured. Go to Settings to configure email."

    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_config.get('from', smtp_config['user'])
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html'))

        with smtplib.SMTP(smtp_config['host'], smtp_config['port']) as server:
            server.starttls()
            server.login(smtp_config['user'], smtp_config['password'])
            server.send_message(msg)

        return True, "Email sent successfully!"
    except Exception as e:
        return False, f"Email failed: {str(e)}"


def send_sms(phone, message):
    """
    SMS placeholder - integrate with your preferred SMS API.
    For Philippines: Semaphore, itexmo, or Globe/Smart APIs.
    Returns (success: bool, message: str)
    """
    # TODO: Integrate with actual SMS gateway
    print(f"[SMS PLACEHOLDER] To: {phone} | Message: {message}")
    return False, "SMS sending is a placeholder. Configure an SMS API in Settings."


# ═══════════════════════════════════════════════════════════════════════════
# NOTIFICATION TEMPLATES
# ═══════════════════════════════════════════════════════════════════════════

def get_order_notification_template(order, customer, template_type='status_update'):
    """Get pre-built notification templates."""
    templates = {
        'status_update': {
            'subject': f"JAD PRINTING - Order {order.order_number} Update",
            'body': f"""
            <h2>Order Status Update</h2>
            <p>Hi {customer.name if customer else 'Valued Customer'},</p>
            <p>Your order <b>{order.order_number}</b> has been updated to: <b>{order.status}</b></p>
            <p>Thank you for choosing JAD PRINTING SHOP!</p>
            """
        },
        'proof_ready': {
            'subject': f"JAD PRINTING - Design Proof Ready for {order.order_number}",
            'body': f"""
            <h2>Design Proof Ready</h2>
            <p>Hi {customer.name if customer else 'Valued Customer'},</p>
            <p>The design proof for your order <b>{order.order_number}</b> is ready for your review.</p>
            <p>Please review and approve so we can proceed with production.</p>
            <p>Thank you! - JAD PRINTING SHOP</p>
            """
        },
        'ready_pickup': {
            'subject': f"JAD PRINTING - Order {order.order_number} Ready for Pickup!",
            'body': f"""
            <h2>Your Order is Ready!</h2>
            <p>Hi {customer.name if customer else 'Valued Customer'},</p>
            <p>Great news! Your order <b>{order.order_number}</b> is now ready for pickup.</p>
            <p>Balance due: <b>₱{order.balance:,.2f}</b></p>
            <p>Thank you for your business! - JAD PRINTING SHOP</p>
            """
        },
        'payment_received': {
            'subject': f"JAD PRINTING - Payment Received for {order.order_number}",
            'body': f"""
            <h2>Payment Confirmation</h2>
            <p>Hi {customer.name if customer else 'Valued Customer'},</p>
            <p>We've received your payment for order <b>{order.order_number}</b>.</p>
            <p>Amount paid: <b>₱{order.amount_paid:,.2f}</b></p>
            <p>Thank you! - JAD PRINTING SHOP</p>
            """
        }
    }
    return templates.get(template_type, templates['status_update'])


# ═══════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════

def save_uploaded_file(uploaded_file, subfolder='designs'):
    """Save a Streamlit uploaded file and return the path."""
    if uploaded_file is None:
        return None
    DATA_DIR = os.getenv("DATA_DIR", os.path.dirname(os.path.abspath(__file__)))
    base_dir = os.path.join(DATA_DIR, 'uploads', subfolder)
    os.makedirs(base_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"{timestamp}_{uploaded_file.name}"
    filepath = os.path.join(base_dir, filename)
    with open(filepath, 'wb') as f:
        f.write(uploaded_file.getbuffer())
    return filepath


def format_currency(amount):
    """Format amount as Philippine Peso."""
    if amount is None:
        return "₱0.00"
    return f"₱{amount:,.2f}"


def get_status_color(status):
    """Return color for order status badges."""
    colors = {
        'Received': '#3498db',
        'Design Proof': '#9b59b6',
        'Production': '#f39c12',
        'Finishing/QC': '#e67e22',
        'Ready for Pickup': '#2ecc71',
        'Completed': '#27ae60',
        'Cancelled': '#e74c3c',
    }
    return colors.get(status, '#95a5a6')


def get_payment_status_color(status):
    """Return color for payment status badges."""
    colors = {
        'Unpaid': '#e74c3c',
        'Partially Paid': '#f39c12',
        'Fully Paid': '#27ae60',
    }
    return colors.get(status, '#95a5a6')

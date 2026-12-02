"""Identidade editorial reutilizável para documentos ReportLab."""
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak
from html import escape

NAVY = colors.HexColor('#142238')
GOLD = colors.HexColor('#D4B478')
INK_GOLD = colors.HexColor('#80652F')
STEEL = colors.HexColor('#334E68')
MUTED = colors.HexColor('#536477')
PAPER = colors.HexColor('#F4F5F7')
LINE = colors.HexColor('#DCE1E7')
WIDTH, HEIGHT = A4
CONTENT = WIDTH - 36*mm - 12

class DocumentDesign:
    def __init__(self, issued, internal=False):
        self.issued = issued
        self.internal = internal

    def _brand(self, canvas, y):
        canvas.setFillColor(NAVY)
        canvas.roundRect(18*mm, y-29, 29, 29, 5, fill=1, stroke=0)
        canvas.setFillColor(GOLD)
        canvas.setFont('Times-Bold', 15)
        canvas.drawCentredString(18*mm+14.5, y-20, 'LC')
        canvas.setFillColor(NAVY)
        canvas.setFont('Helvetica-Bold', 13)
        canvas.drawString(18*mm+39, y-12, 'LexControl')
        canvas.setFillColor(MUTED)
        canvas.setFont('Helvetica', 7)
        canvas.drawString(18*mm+39, y-24, 'GESTÃO JURÍDICA')

    def page(self, canvas, document):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, HEIGHT-6, WIDTH, 6, fill=1, stroke=0)
        self._brand(canvas, HEIGHT-19*mm if document.page == 1 else HEIGHT-11*mm)
        canvas.setFont('Helvetica-Bold', 7)
        canvas.setFillColor(INK_GOLD)
        canvas.drawRightString(WIDTH-18*mm, HEIGHT-(24 if document.page == 1 else 16)*mm, 'USO INTERNO' if self.internal else 'CONFIDENCIAL')
        canvas.setStrokeColor(GOLD)
        y = HEIGHT-(34 if document.page == 1 else 25)*mm
        canvas.line(18*mm,y,WIDTH-18*mm,y)
        canvas.line(18*mm,15*mm,WIDTH-18*mm,15*mm)
        canvas.setFillColor(MUTED)
        canvas.setFont('Helvetica',8)
        canvas.drawString(18*mm,9*mm,f'Documento confidencial  |  Emissão: {self.issued}')
        canvas.drawRightString(WIDTH-18*mm,9*mm,f'Página {document.page}')
        canvas.restoreState()

    def cover(self, story, name, count, sections):
        def p(text, font='Helvetica', size=10, color=NAVY, leading=None):
            return Paragraph(text, ParagraphStyle('Cover',fontName=font,fontSize=size,leading=leading or size*1.3,textColor=color))
        story.extend([Spacer(1,40*mm),p('RELATÓRIO INDIVIDUAL', 'Helvetica-Bold',10,INK_GOLD),Spacer(1,10),p('Dossiê<br/>Jurídico','Times-Roman',43, NAVY,46),Spacer(1,12),p('Consolidação cadastral e acompanhamento jurídico',size=11,color=MUTED),Spacer(1,24*mm)])
        box=Table([[p('CLIENTE','Helvetica-Bold',9,INK_GOLD)],[p(escape(str(name)),'Helvetica-Bold',23)]],colWidths=[CONTENT],hAlign='LEFT')
        box.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PAPER),('LINEBEFORE',(0,0),(0,-1),3,GOLD),('LEFTPADDING',(0,0),(-1,-1),16),('RIGHTPADDING',(0,0),(-1,-1),16),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),10)]))
        story.extend([box,Spacer(1,12*mm)])
        metrics=Table([[p('CASOS INCLUÍDOS',size=8,color=MUTED),p('SEÇÕES',size=8,color=MUTED),p('EMISSÃO',size=8,color=MUTED)],[p(f'{count:02d}','Helvetica-Bold',19),p(f'{sections:02d}','Helvetica-Bold',19),p(self.issued,'Helvetica-Bold',16)]],colWidths=[CONTENT/3]*3,hAlign='LEFT')
        metrics.setStyle(TableStyle([('LINEABOVE',(0,0),(-1,0),0.6,LINE),('TOPPADDING',(0,0),(-1,-1),8),('LEFTPADDING',(0,0),(-1,-1),0)]))
        story.extend([metrics,Spacer(1,15*mm),p('Confidencialidade e finalidade','Helvetica-Bold',10),Spacer(1,5),p('Documento elaborado com base nos registros disponíveis na data de emissão. Destinado a destinatários devidamente autorizados.',size=9,color=MUTED),PageBreak()])

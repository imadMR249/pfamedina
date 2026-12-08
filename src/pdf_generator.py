"""Générateur automatique de devis PDF (ReportLab) pour AIRPRO MAROC."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from config import COMPANY_INFO, DB_PATH, GENERATED_DEVIS_DIR
from src.db import get_connection

NAVY = colors.HexColor("#0F2547")
ORANGE = colors.HexColor("#F5820D")
SLATE = colors.HexColor("#5B6B82")
LIGHT_BG = colors.HexColor("#F4F6F9")
BORDER = colors.HexColor("#E2E8F0")


def format_mad(value: float) -> str:
    """Formate un montant à la française : 6 400,00."""
    formatted = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return formatted


def generate_devis_pdf(
    id_devis: str,
    db_path: Path = DB_PATH,
    output_dir: Path = GENERATED_DEVIS_DIR,
) -> Path:
    """Génère le fichier PDF officiel du devis et retourne son chemin."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            """
            SELECT d.*, c.nom_entreprise, c.ville, c.secteur_activite,
                   c.type_client, c.ice, c.telephone, c.email
            FROM devis d
            JOIN clients c ON d.id_client = c.id_client
            WHERE d.id_devis = ? OR d.numero_devis = ?
            """,
            (id_devis, id_devis),
        ).fetchone()
        if not row:
            raise ValueError(f"Devis introuvable: {id_devis}")

        lignes = conn.execute(
            "SELECT * FROM lignes_devis WHERE id_devis = ? ORDER BY id_ligne ASC",
            (row["id_devis"],),
        ).fetchall()
        devis_data = dict(row)
        lignes_data = [dict(l) for l in lignes]
    finally:
        conn.close()

    output_dir.mkdir(parents=True, exist_ok=True)
    filename = devis_data.get("pdf_filename") or f"devis_{devis_data['numero_devis']}.pdf"
    pdf_path = output_dir / filename

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4
    margin_x = 22 * mm
    content_w = width - 2 * margin_x

    # En-tête AIRPRO MAROC + DEVIS
    y = height - 26 * mm
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(NAVY)
    c.drawString(margin_x, y, "AIR")
    w_air = c.stringWidth("AIR", "Helvetica-Bold", 20)
    c.setFillColor(ORANGE)
    c.drawString(margin_x + w_air, y, "PRO")
    w_pro = c.stringWidth("PRO", "Helvetica-Bold", 20)
    c.setFillColor(NAVY)
    c.drawString(margin_x + w_air + w_pro, y, " MAROC")

    c.setFont("Helvetica", 9.5)
    c.setFillColor(SLATE)
    c.drawString(margin_x, y - 6 * mm, COMPANY_INFO["subtitle"])

    c.setFont("Helvetica-Bold", 18)
    c.setFillColor(NAVY)
    c.drawRightString(width - margin_x, y, "DEVIS")

    try:
        date_str = datetime.strptime(devis_data["date_demande"], "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:
        date_str = devis_data["date_demande"]

    c.setFont("Helvetica", 9.5)
    c.setFillColor(SLATE)
    c.drawRightString(
        width - margin_x,
        y - 6 * mm,
        f"N° {devis_data['numero_devis']}  •  {date_str}",
    )

    # Ligne orange de séparation
    y_line = y - 12 * mm
    c.setStrokeColor(ORANGE)
    c.setLineWidth(2.2)
    c.line(margin_x, y_line, width - margin_x, y_line)

    # Bloc Client
    box_h = 24 * mm
    box_y = y_line - 8 * mm - box_h
    c.setFillColor(LIGHT_BG)
    c.roundRect(margin_x, box_y, content_w, box_h, 4 * mm, fill=1, stroke=0)

    type_label = devis_data.get("type_client") or "Entreprise"
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(NAVY)
    c.drawString(margin_x + 6 * mm, box_y + box_h - 7 * mm, f"Client ({type_label.lower()})")

    c.setFont("Helvetica", 10.5)
    c.setFillColor(colors.HexColor("#1E293B"))
    c.drawString(margin_x + 6 * mm, box_y + box_h - 13 * mm, devis_data["nom_entreprise"])

    sub_parts = []
    if devis_data.get("ice"):
        sub_parts.append(f"ICE : {devis_data['ice']}")
    if devis_data.get("ville"):
        sub_parts.append(devis_data["ville"])
    if devis_data.get("secteur_activite"):
        sub_parts.append(devis_data["secteur_activite"])
    c.setFont("Helvetica", 9)
    c.setFillColor(SLATE)
    c.drawString(margin_x + 6 * mm, box_y + box_h - 19 * mm, "  •  ".join(sub_parts))

    # Tableau des lignes
    table_y = box_y - 12 * mm
    header_h = 10 * mm
    c.setFillColor(NAVY)
    c.rect(margin_x, table_y - header_h, content_w, header_h, fill=1, stroke=0)

    col_des = margin_x + 4 * mm
    col_qte = margin_x + content_w * 0.56
    col_pu = margin_x + content_w * 0.77
    col_tot = width - margin_x - 4 * mm

    c.setFont("Helvetica-Bold", 9.5)
    c.setFillColor(colors.white)
    text_y = table_y - 6.7 * mm
    c.drawString(col_des, text_y, "Désignation")
    c.drawRightString(col_qte, text_y, "Qté")
    c.drawRightString(col_pu, text_y, "PU (MAD)")
    c.drawRightString(col_tot, text_y, "Total")

    cur_y = table_y - header_h
    row_h = 10.5 * mm
    c.setFont("Helvetica", 9.5)

    for idx, line in enumerate(lignes_data):
        cur_y -= row_h
        if idx % 2 == 1:
            c.setFillColor(colors.HexColor("#FAFBFD"))
            c.rect(margin_x, cur_y, content_w, row_h, fill=1, stroke=0)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.5)
        c.line(margin_x, cur_y, width - margin_x, cur_y)

        ty = cur_y + 3.6 * mm
        c.setFillColor(colors.HexColor("#1E293B"))
        des = line["designation"][:55]
        c.drawString(col_des, ty, des)
        c.drawRightString(col_qte, ty, str(line["quantite"]))
        c.drawRightString(col_pu, ty, format_mad(float(line["prix_unitaire_mad"])))
        c.setFont("Helvetica-Bold", 9.5)
        c.drawRightString(col_tot, ty, format_mad(float(line["total_ligne_mad"])))
        c.setFont("Helvetica", 9.5)

    # Totaux HT / TVA / TTC
    tot_y = cur_y - 12 * mm
    label_x = margin_x + content_w * 0.55
    val_x = width - margin_x - 4 * mm

    c.setFont("Helvetica", 10)
    c.setFillColor(colors.HexColor("#334155"))
    c.drawString(label_x, tot_y, "Total HT")
    c.drawRightString(val_x, tot_y, format_mad(float(devis_data["total_ht_mad"])))

    tot_y -= 7 * mm
    c.drawString(label_x, tot_y, "TVA 20 %")
    c.drawRightString(val_x, tot_y, format_mad(float(devis_data["tva_mad"])))

    tot_y -= 11 * mm
    pill_x = label_x - 4 * mm
    pill_w = (width - margin_x) - pill_x
    c.setFillColor(ORANGE)
    c.roundRect(pill_x, tot_y - 2.5 * mm, pill_w, 9.5 * mm, 2.5 * mm, fill=1, stroke=0)

    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(colors.white)
    c.drawString(label_x, tot_y + 0.8 * mm, "Total TTC")
    c.drawRightString(val_x, tot_y + 0.8 * mm, f"{format_mad(float(devis_data['total_ttc_mad']))} MAD")

    # Conditions & Détails techniques synthétiques
    if devis_data.get("commentaire_client"):
        note_y = tot_y - 18 * mm
        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(NAVY)
        c.drawString(margin_x, note_y, "Notes & conditions :")
        c.setFont("Helvetica", 8.8)
        c.setFillColor(SLATE)
        c.drawString(margin_x, note_y - 5 * mm, devis_data["commentaire_client"][:110])

    # Pied de page
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.7)
    c.line(margin_x, 24 * mm, width - margin_x, 24 * mm)
    c.setFont("Helvetica", 8.5)
    c.setFillColor(SLATE)
    c.drawString(
        margin_x,
        18 * mm,
        f"Devis généré automatiquement (ReportLab)  •  Validité {COMPANY_INFO['validity_days']} jours",
    )
    c.drawString(
        margin_x,
        13 * mm,
        f"{COMPANY_INFO['name']}  •  {COMPANY_INFO['address']}  •  ICE : {COMPANY_INFO['ice']}  •  {COMPANY_INFO['rc']}",
    )

    c.showPage()
    c.save()
    return pdf_path

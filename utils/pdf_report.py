"""Dependency-free PDF report generation for the purlin design workflow."""

from __future__ import annotations

from datetime import datetime


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_line(text: str, width: int = 92) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def _build_pdf(lines: list[str]) -> bytes:
    """Build a minimal single-font, multi-page PDF document."""

    objects: list[bytes] = []

    def add_object(payload: bytes) -> int:
        objects.append(payload)
        return len(objects)

    font_obj = add_object(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_objs: list[int] = []
    page_width = 595
    page_height = 842
    left = 42
    top = 790
    line_height = 14
    lines_per_page = 52

    for start in range(0, len(lines), lines_per_page):
        page_lines = lines[start : start + lines_per_page]
        commands = ["BT", "/F1 10 Tf", f"{left} {top} Td"]
        for index, line in enumerate(page_lines):
            if index:
                commands.append(f"0 -{line_height} Td")
            commands.append(f"({_pdf_escape(line)}) Tj")
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1", "replace")
        content_obj = add_object(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
        page_obj = add_object(
            f"<< /Type /Page /Parent 0 0 R /MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 {font_obj} 0 R >> >> /Contents {content_obj} 0 R >>".encode()
        )
        page_objs.append(page_obj)

    pages_kids = " ".join(f"{obj} 0 R" for obj in page_objs)
    pages_obj = add_object(f"<< /Type /Pages /Kids [{pages_kids}] /Count {len(page_objs)} >>".encode())

    # Patch parent placeholders after the /Pages object number is known.
    for obj in page_objs:
        objects[obj - 1] = objects[obj - 1].replace(b"/Parent 0 0 R", f"/Parent {pages_obj} 0 R".encode())

    catalog_obj = add_object(f"<< /Type /Catalog /Pages {pages_obj} 0 R >>".encode())

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, payload in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode())
        pdf.extend(payload)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_obj} 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode()
    )
    return bytes(pdf)


def generate_purlin_pdf(r: dict, project: str = "") -> bytes:
    """Return a compact PDF design report as bytes."""

    raw_lines = [
        "PURLIN DESIGN REPORT",
        "IS 800:2007 | IS 875 Parts 1-3 | SP 6(1):1964",
        "",
        f"Project: {project or '-'}",
        f"Date: {datetime.today().strftime('%d %b %Y')}",
        f"Section: {r['section_name']}",
        f"Overall status: {r['overall_status']}",
        "",
        "1. DESIGN INPUTS",
        f"Span / spacing / roof slope: {r['span_m']:.2f} m / {r['spacing_m']:.2f} m / {r['slope_deg']:.1f} deg",
        f"Dead load / live load: {r['dead_load']:.2f} / {r['live_load']:.2f} kN/m2",
        f"Wind pressure, Cpe, Cpi: {r['wind_pressure']:.2f} kN/m2, {r['Cpe']:.2f}, {r['Cpi']:.2f}",
        f"Steel grade / gamma_m0: fy = {r['fy']:.0f} MPa / {r['gm0']:.2f}",
        "",
        "2. LOAD CALCULATION",
        f"Purlin self-weight = {r['sw_kNm']:.4f} kN/m",
        f"Total dead line load = {r['w_DL']:.4f} kN/m; live line load = {r['w_LL']:.4f} kN/m",
        f"Wind line load = qd(Cpe-Cpi)s = {r['w_wind']:.4f} kN/m",
        f"Governing load combination = {r['governing_combo']}",
    ]
    for name, vals in r["load_combinations"].items():
        raw_lines.append(f"  {name}: wz,d = {vals[0]:.4f} kN/m, wy,d = {vals[1]:.4f} kN/m")

    cls = r["section_class"]
    raw_lines.extend([
        "",
        "3. SECTION CLASSIFICATION",
        f"epsilon = {cls['epsilon']:.4f}",
        f"Flange b/tf = {cls['b_tf']:.2f} -> {cls['flange_class']}; web d/tw = {cls['d_tw']:.2f} -> {cls['web_class']}",
        f"Overall section class = {cls['overall']}",
        "",
        "4. DESIGN CHECKS",
        f"Biaxial bending: Mz = {r['Mz_kNm']:.3f} kNm, My = {r['My_kNm']:.3f} kNm; Mdz = {r['Mdz_kNm']:.3f} kNm, Mdy = {r['Mdy_kNm']:.3f} kNm; utilisation = {100*r['biaxial_ratio']:.1f}%; status = {'PASS' if r['biaxial_ok'] else 'FAIL'}",
        f"Shear: Vz = {r['Vz_kN']:.3f} kN; Vd = {r['Vd_kN']:.3f} kN; status = {'PASS' if r['shear_ok'] else 'FAIL'}",
        f"Deflection: delta = {r['delta_max_mm']:.3f} mm; limit = {r['delta_limit_mm']:.3f} mm; status = {'PASS' if r['defl_ok'] else 'FAIL'}",
        "",
        "This report is a calculation aid and should be reviewed by a qualified engineer before issue for construction.",
    ])

    wrapped = [wrapped for line in raw_lines for wrapped in _wrap_line(line)]
    return _build_pdf(wrapped)

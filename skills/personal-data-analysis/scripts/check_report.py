"""Read-only checks for the default report style."""
import argparse
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def pdf_issues(path):
    import fitz
    issues = []
    with fitz.open(path) as doc:
        for page in doc:
            num = page.number + 1
            fonts = page.get_fonts(full=True)
            def name(font):
                return re.sub(r"^[A-Z]{6}\+", "", font).lower()
            embedded = {name(f[3]) for f in fonts if f[0] and doc.extract_font(f[0])[3]}
            used = set()
            for run in page.get_texttrace():
                if run["type"] == 3 or run.get("opacity", 1) == 0:
                    continue
                glyphs = [c for c in run["chars"] if not chr(c[0]).isspace()]
                if not glyphs:
                    continue
                used.add(name(run["font"]))
                if any(c[1] == 0 or c[0] in (0, 65533) for c in glyphs):
                    issues.append(f"Page {num} has missing glyphs")
            if not used:
                issues.append(f"Page {num} has no visible text to verify")
            for item in used:
                if item not in embedded or not re.fullmatch(r"kaiti(?:[-,](?:regular|bold|\d+))*", item):
                    issues.append(f"Page {num} requires embedded KaiTi, found {item}")
    return sorted(set(issues))


def pptx_issues(path):
    issues = []
    with ZipFile(path) as z:
        canvas = ET.fromstring(z.read("ppt/presentation.xml")).find("{*}sldSz")
        if canvas is None or any(abs(int(canvas.get(k, 0))/360000-size) > 0.15
                                 for k, size in (("cx", 33.87), ("cy", 19.05))):
            issues.append("Check slide size, expected 33.87 x 19.05 cm")
        slides = [f for f in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", f)]
        if not slides:
            issues.append("No slides")
        for part in slides:
            root = ET.fromstring(z.read(part))
            for shape in root.findall(".//{*}sp"):
                offset = shape.find("./{*}spPr/{*}xfrm/{*}off")
                extent = shape.find("./{*}spPr/{*}xfrm/{*}ext")
                if offset is None or extent is None:
                    continue
                top_bar = (int(offset.get("y")) < 1.6*360000 and
                           int(extent.get("cx")) > 20*360000 and
                           .7*360000 <= int(extent.get("cy")) <= 1.5*360000)
                if top_bar:
                    caption = "".join(t.text or "" for t in shape.findall(".//{*}t"))
                    sizes = [int(n.get("sz")) for n in shape.findall(".//{*}rPr[@sz]")]
                    if len(caption.strip()) > 45 or (sizes and min(sizes) < 1600):
                        issues.append(f"{part} check headline length or size")
            for cell in root.findall(".//{*}tbl/{*}tr[1]/{*}tc"):
                fill = cell.find("./{*}tcPr/{*}solidFill/{*}srgbClr")
                if fill is not None and fill.get("val", "").upper() != "833C0C":
                    issues.append(f"{part} check table header color")
    return sorted(set(issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    fmt = args.path.suffix.lower()
    if fmt == ".pdf":
        issues = pdf_issues(args.path)
    elif fmt == ".pptx":
        issues = pptx_issues(args.path)
    else:
        parser.error("Expected a PDF or PPTX file")
    if issues:
        raise SystemExit("\n".join(issues))
    print("Automated checks passed. Review the rendered pages before delivery.")


if __name__ == "__main__":
    main()

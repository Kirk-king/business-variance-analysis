import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/personal-data-analysis/scripts"))
from check_report import pptx_issues


class ReportCheck(unittest.TestCase):
    def inspect(self, height, points, head):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "case.pptx"
            with ZipFile(source, "w") as package:
                package.writestr("ppt/presentation.xml",
                    f'<presentation><sldSz cx="12192000" cy="{height}"/></presentation>')
                package.writestr("ppt/slides/slide1.xml", f"""
                    <sld><sp><spPr><xfrm>
                    <off x="222000" y="90000"/><ext cx="11000000" cy="360000"/>
                    </xfrm></spPr><txBody><p><r><rPr sz="{points*100}"/>
                    <t>Headline</t></r></p></txBody></sp>
                    <tbl><tr><tc><tcPr><solidFill><srgbClr val="{head}"/></solidFill></tcPr>
                    </tc></tr></tbl></sld>""")
            return pptx_issues(source)

    def test_slide(self):
        self.assertFalse(self.inspect(6858000, 16, "833C0C"))

    def test_slide_canvas_and_type(self):
        self.assertTrue(self.inspect(100, 16, "833C0C"))
        self.assertTrue(self.inspect(6858000, 11, "833C0C"))
        self.assertTrue(self.inspect(6858000, 16, "0000FF"))

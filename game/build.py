"""Nhúng phông chữ vào nguon.html để game chạy không cần mạng."""
import base64
from pathlib import Path

goc = Path(__file__).parent
VN = "U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB"
css = ""
for ten, tep in (("Baloo 2", "baloo-2"), ("Nunito", "nunito")):
    for bo in ("latin", "vietnamese"):
        b64 = base64.b64encode((goc / f"font/{tep}-{bo}-wght-normal.woff2").read_bytes()).decode()
        vung = f"unicode-range:{VN};" if bo == "vietnamese" else "unicode-range:U+0000-00FF,U+2000-206F,U+20AC,U+2212;"
        css += f"@font-face{{font-family:'{ten}';font-weight:400 800;font-display:block;{vung}src:url(data:font/woff2;base64,{b64}) format('woff2')}}\n"
trang = (goc / "nguon.html").read_text("utf-8")
assert "/*PHONG*/" in trang
(goc / "chieu-thong-tha.html").write_text(trang.replace("/*PHONG*/", css), "utf-8")

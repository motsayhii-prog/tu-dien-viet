"""Kho từ vựng: lưu trong SQLite, tra cứu có dấu và không dấu."""
import csv
import os
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from pathlib import Path

THU_MUC = Path(__file__).resolve().parent
COT = ["tu", "loai", "nghia", "gan_nghia", "sac_thai", "ngu_canh", "cau_mau", "tranh"]
LOAI_THANH_NGU = ("thành ngữ", "tục ngữ")

# Từ ngữ pháp và đại từ: lặp là bình thường, không tính khi soi bài.
TU_BO_QUA = set(
    "và là của có cho không được với các những một này đó thì mà để trong khi như ở ra vào "
    "lên xuống đi đến từ hay hoặc nhưng nên cũng đã đang sẽ rất lại còn chỉ người mình em "
    "chị anh bạn shop ạ nhé nha thôi vẫn cả nhiều hơn nhất về theo tại do bị bằng cái chiếc "
    "con việc nếu vì ai gì nào sao rồi luôn mới tôi ta họ nó hai ba".split()
)


def duong_dan_db() -> Path:
    return Path(os.environ.get("TUDIEN_DB", THU_MUC / "tudien.db"))


def chuan(s: str) -> str:
    """Chữ thường, Unicode NFC, bỏ dấu câu và khoảng trắng thừa."""
    s = unicodedata.normalize("NFC", s).lower()
    return " ".join(re.findall(r"\w+", s))


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", chuan(s).replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def mo() -> sqlite3.Connection:
    db = sqlite3.connect(duong_dan_db())
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS tu_vung (khoa TEXT PRIMARY KEY, "
        + ", ".join(f"{c} TEXT NOT NULL DEFAULT ''" for c in COT)
        + ")"
    )
    return db


def luu(db: sqlite3.Connection, muc: dict) -> None:
    """Thêm từ mới; từ đã có thì chỉ ghi đè những ô được điền."""
    gia_tri = {c: unicodedata.normalize("NFC", (muc.get(c) or "").strip()) for c in COT}
    khoa = chuan(gia_tri["tu"])
    if not khoa:
        raise ValueError("Thiếu cột 'tu'")
    cap_nhat = ", ".join(f"{c}=CASE WHEN excluded.{c}='' THEN {c} ELSE excluded.{c} END" for c in COT)
    db.execute(
        f"INSERT INTO tu_vung (khoa, {', '.join(COT)}) VALUES ({', '.join('?' * (len(COT) + 1))}) "
        f"ON CONFLICT(khoa) DO UPDATE SET {cap_nhat}",
        [khoa, *gia_tri.values()],
    )


def nap_csv(duong_dan) -> int:
    with open(duong_dan, encoding="utf-8-sig", newline="") as f:
        doc = csv.DictReader(f)
        if "tu" not in (doc.fieldnames or []):
            raise ValueError(f"File CSV phải có dòng tiêu đề với cột 'tu'. Các cột: {', '.join(COT)}")
        cac_dong = [d for d in doc if (d.get("tu") or "").strip()]
    with closing(mo()) as db, db:
        for d in cac_dong:
            luu(db, d)
    return len(cac_dong)


def xuat_csv(duong_dan) -> int:
    muc = tat_ca()
    with open(duong_dan, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COT)
        w.writeheader()
        w.writerows({c: m[c] for c in COT} for m in muc)
    return len(muc)


def tat_ca() -> list[dict]:
    with closing(mo()) as db:
        return [dict(r) for r in db.execute("SELECT * FROM tu_vung ORDER BY rowid")]


def gon(m: dict) -> dict:
    return {c: m[c] for c in COT if m[c]}


def tach(s: str) -> list[str]:
    return [x.strip() for x in s.split(";") if x.strip()]


def tra(tu: str) -> dict:
    muc, khoa = tat_ca(), chuan(tu)
    if not khoa:
        return {"tim_thay": False, "ket_qua": []}
    dung = [m for m in muc if m["khoa"] == khoa]
    if not dung and bo_dau(tu) == khoa:  # người dùng gõ không dấu
        dung = [m for m in muc if bo_dau(m["tu"]) == khoa]
    if dung:
        return {"tim_thay": True, "ket_qua": [gon(m) for m in dung]}
    lien_quan = [m for m in muc if khoa in map(chuan, tach(m["gan_nghia"]))]
    return {
        "tim_thay": False,
        "ghi_chu": "Kho chưa có mục riêng cho từ này; dưới đây là các mục coi nó là từ gần nghĩa.",
        "ket_qua": [gon(m) for m in lien_quan[:10]],
    }


def goi_y(chu_de: str, so_luong: int = 12, chi_thanh_ngu: bool = False) -> list[dict]:
    """Xếp hạng theo số tiếng trùng; trùng ở ngữ cảnh được tính nặng hơn."""
    co_dau = bo_dau(chu_de) != chuan(chu_de)
    dang = chuan if co_dau else bo_dau
    tieng = {t for t in dang(chu_de).split() if t not in TU_BO_QUA}
    ket_qua = []
    for m in tat_ca():
        if (m["loai"] in LOAI_THANH_NGU) != chi_thanh_ngu or m["loai"] == "từ sáo":
            continue
        diem = 0
        for cot, he_so in (("ngu_canh", 3), ("tu", 2), ("gan_nghia", 1), ("nghia", 1)):
            cac_cum = [set(dang(x).split()) for x in tach(m[cot])]
            if cot == "ngu_canh":  # "lời chúc Tết" phải khớp cả "lời chúc" lẫn "Tết"
                cac_cum = [set().union(*cac_cum)]
            diem += he_so * max((len(tieng & c) for c in cac_cum), default=0)
        if diem:
            ket_qua.append((diem, m))
    ket_qua.sort(key=lambda x: -x[0])
    # Bỏ mục khớp yếu (dưới nửa điểm cao nhất) để tránh gợi ý lạc đề.
    ket_qua = [x for x in ket_qua if x[0] * 2 >= ket_qua[0][0]]
    return [gon(m) for _, m in ket_qua[: max(1, min(so_luong, 50))]]


def soi(bai_viet: str, nguong: int = 2) -> dict:
    """Đếm từ lặp và bắt từ sáo. Cụm dài được khớp trước để không đếm trùng."""
    muc = {m["khoa"]: m for m in tat_ca()}
    dai_nhat = max((len(k.split()) for k in muc), default=1)
    dem, le = Counter(), Counter()
    for doan in re.split(r"[.,;:!?\n()\"“”]+", bai_viet):
        tieng, i = chuan(doan).split(), 0
        while i < len(tieng):
            for n in range(min(dai_nhat, len(tieng) - i), 0, -1):
                cum = " ".join(tieng[i : i + n])
                if cum in muc:
                    dem[cum] += 1
                    i += n
                    break
            else:
                if tieng[i] not in TU_BO_QUA and not tieng[i].isdigit():
                    le[tieng[i]] += 1
                i += 1
    nguong = max(2, nguong)
    return {
        "tu_lap": [
            {"tu": muc[k]["tu"], "so_lan": n, "thay_bang": tach(muc[k]["gan_nghia"]), "luu_y": muc[k]["tranh"]}
            for k, n in dem.most_common()
            if n >= nguong and muc[k]["loai"] != "từ sáo"
        ],
        "tu_sao": [
            {"tu": muc[k]["tu"], "so_lan": n, "thay_bang": tach(muc[k]["gan_nghia"]), "goi_y": muc[k]["cau_mau"]}
            for k, n in dem.most_common()
            if muc[k]["loai"] == "từ sáo"
        ],
        "tieng_lap_chua_co_trong_kho": [{"tieng": t, "so_lan": n} for t, n in le.most_common(10) if n >= nguong + 1],
    }

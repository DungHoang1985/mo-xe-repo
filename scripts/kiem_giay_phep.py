"""Cổng giấy phép: đọc tệp git đang theo dõi, không gọi mạng, chỉ dùng thư viện chuẩn.

    python -I scripts/kiem_giay_phep.py [gốc-kho] [--chinh-sach tệp.json]

Xanh thì qua. Vàng chỉ qua khi có ngoại lệ còn hạn, khớp vân tay. Đỏ luôn trượt.
Mã thoát: 0 qua, 1 có mục bị chặn, 2 không kiểm được (lỗi đầu vào).
"""

import argparse
import datetime
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath

XANH, VANG, DO = 0, 1, 2
NHAN = {XANH: "xanh", VANG: "vàng", DO: "đỏ"}

# SHA-256 của toàn văn sau chuan_hoa(). Thêm một điều khoản là lệch mã, rơi về vàng.
MAU_NGUYEN_VAN = {
    "0cf21bdfd1964a97a8615e128534845826afbc887edc95aa5c925cbf64386b5c": "MIT",
    "217da0747cec63a2e734185db11cbaa819bcd9e5b83cd12f812128fffe66e26a": "ISC",
    "986c3c3199a93b916c8f2e0aeed57819bcbdcb2cd9d99902dcc9d74b53f93a74": "BSD-2-Clause",
    "53075742228962c7ea381b8242c64602fa32e7b8f52facb6d13ee4f9c596ddfa": "BSD-3-Clause",
    "25a274d52b3014d9bd64e0f3362fd279ac1655f163d5c518f6b9f6c43354802c": "0BSD",
    "7a4d92cdb11d254973a073803be1148a5402f1b2ca67808cdb3ef78b596102cd": "Unlicense",
    "2106cd4f7c9f6d4a9e5f54c911e4ff372736db5467794e4b89bcea996afde21c": "CC0-1.0",
    "1ea51b4fb8db71cbb7fcf3eada9bdec2dcd567d853ac36ce4b7f0a49d0a28496": "Apache-2.0",
    "d3b761037b99e5cb84d7615d780e864d6d33a661f7613e225a5e78983311b5f9": "Apache-2.0",  # không kèm phụ lục
}
MA_XANH = {ma.upper() for ma in MAU_NGUYEN_VAN.values()}
TIEU_DE = (
    "the mit license mit", "the mit license", "mit license", "the isc license", "isc license",
    "bsd 2 clause license", "bsd 3 clause license", "bsd zero clause license",
    "zero clause bsd license",
)
# Chỉ để gọi tên cho người đọc và cho "do_them". Không bao giờ cho qua.
DOAN_TEN = (
    ("gnu affero general public license", "AGPL"),
    ("gnu lesser general public license", "LGPL"),
    ("gnu general public license", "GPL"),
    ("mozilla public license", "MPL"),
    ("server side public license", "SSPL"),
    ("business source license", "BUSL"),
    ("elastic license", "Elastic"),
    ("polyform", "PolyForm"),
    ("noncommercial", "CC-BY-NC"),
    ("attribution sharealike", "CC-BY-SA"),
    ("permission is hereby granted free of charge", "MIT-sửa-đổi"),
    ("redistribution and use in source and binary forms", "BSD-sửa-đổi"),
    ("apache license", "Apache-sửa-đổi"),
)
CAM_AI = re.compile(r"\b(?:mitnc|no (?:claude|anthropic|openai|ai|llm)|excluded party)\b")
NHA_AI = re.compile(r"\b(?:anthropic|claude|openai|chatgpt|gemini|copilot)\b")
TU_LOAI_TRU = re.compile(r"\b(?:except|exclud\w*|prohibit\w*|forbid\w*|not permitted|no license)\b")

# Có một từ này thì dòng "Copyright ..." không còn là dòng bản quyền thuần.
TU_DIEU_KHOAN = re.compile(
    r"\b(?:no|not|may|must|only|except|unless|shall|without|exclud|prohibit|forbid|requir|commercial|permi|grant|allow"
    r"|us(?:e|es|ed|ing|age)\b|licen[cs]e[sd]?\b)")

DUOI_MA = {".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".yml", ".yaml", ".toml", ".cs", ".go",
           ".rs", ".rb", ".java", ".ps1", ".sh", ".css", ".png", ".svg"}
TEN_GIAY_PHEP = re.compile(r"(?:(?:un)?licen[cs]es?|copying)(?:[-_. ].*)?|.*[-_. ]licen[cs]e", re.I)
TEN_THONG_BAO = re.compile(r"(?:notice|third[-_ ]?party.*)(?:\..*)?", re.I)
DAU_SPDX = re.compile(r"^[\s/#*;<!%-]*SPDX-License-Identifier:\s*(.+?)\s*(?:\*/|-->|#\})?\s*$", re.I | re.M)
KHOA_CHUA_DOC = re.compile(
    r"requirements.*\.txt|poetry\.lock|uv\.lock|pipfile\.lock|yarn\.lock|pnpm-lock\.yaml|cargo\.lock|go\.sum", re.I)
THU_MUC_NHUNG = ["vendor", "vendors", "third_party", "third-party", "external"]


class LoiDauVao(Exception):
    pass


def bam(du_lieu):
    if isinstance(du_lieu, str):
        du_lieu = du_lieu.encode("utf-8")
    return hashlib.sha256(du_lieu.replace(b"\r\n", b"\n")).hexdigest()


def la_dong_ban_quyen(dong):
    """Dòng bản quyền thuần. Dòng dài hoặc có từ mang nghĩa điều khoản thì giữ lại để so."""
    dong = dong.strip().strip("*#> ").lower()
    if dong.rstrip(".") == "all rights reserved":
        return True
    if len(dong) > 120 or TU_DIEU_KHOAN.search(dong):
        return False
    if re.match(r"(?:copyright\s*)?(?:\(c\)|©|copyright [\[{]?(?:\d{4}|yyyy|year))", dong):
        return True
    # "Copyright Tên Người": loại các dòng thân bài tình cờ xuống dòng ngay chữ copyright.
    con_lai = dong.replace("all rights reserved", "")
    return (con_lai.startswith("copyright ")
            and re.search(r"notice|holder|owner|licen|statement|law|right[s ]|interest", con_lai[10:]) is None)


def chuan_hoa(van_ban, bo_ban_quyen=True):
    dong = van_ban.lstrip("\ufeff").splitlines()
    if bo_ban_quyen:
        dong = [d for d in dong if not la_dong_ban_quyen(d)]
    dong = [re.sub(r"^\s*(?:\d\.|[-*•])\s+", "", d) for d in dong]  # số thứ tự, gạch đầu dòng
    chu = "\n".join(dong).lower().replace("https://", "http://")
    chu = " ".join(re.sub(r"[\W_]+", " ", chu).split())
    if bo_ban_quyen:
        for tieu_de in TIEU_DE:
            if chu.startswith(tieu_de + " "):
                return chu[len(tieu_de) + 1:]
    return chu


def co_cam_ai(van_ban):
    chu = chuan_hoa(van_ban)
    return bool(CAM_AI.search(chuan_hoa(van_ban, False)) or (NHA_AI.search(chu) and TU_LOAI_TRU.search(chu)))


def xep_van_ban(van_ban):
    """Trả (màu, tên) cho toàn văn một tệp giấy phép."""
    if co_cam_ai(van_ban):
        return DO, "loại-trừ-AI"
    chu = chuan_hoa(van_ban)
    ma = MAU_NGUYEN_VAN.get(bam(chu))
    if ma:
        return XANH, ma
    if "commons clause" in chu:
        return VANG, "Commons-Clause"
    # Lấy tên xuất hiện sớm nhất: MPL và GPL có nhắc AGPL ở giữa bài.
    thay = [(chu.find(mau), ten) for mau, ten in DOAN_TEN if mau in chu]
    return VANG, min(thay)[1] if thay else "không-nhận-ra"


def xep_bieu_thuc(bieu_thuc):
    """SPDX: OR lấy vế tốt nhất, AND lấy vế xấu nhất. Không đọc được thì vàng."""
    the = re.findall(r"\(|\)|[^\s()]+", bieu_thuc)
    vi_tri = 0

    def xem():
        return the[vi_tri].upper() if vi_tri < len(the) else None

    def don():
        nonlocal vi_tri
        if xem() in (None, ")", "AND", "OR", "WITH"):
            raise ValueError
        if xem() == "(":
            vi_tri += 1
            mau = hoac()
            if xem() != ")":
                raise ValueError
            vi_tri += 1
            return mau
        ma = xem()
        vi_tri += 1
        if xem() == "WITH":
            vi_tri += 2
            if vi_tri > len(the):
                raise ValueError
        if CAM_AI.search(re.sub(r"[\W_]+", " ", ma.lower())):
            return DO
        return XANH if ma in MA_XANH else VANG

    def va():
        nonlocal vi_tri
        mau = don()
        while xem() == "AND":
            vi_tri += 1
            mau = max(mau, don())
        return mau

    def hoac():
        nonlocal vi_tri
        mau = va()
        while xem() == "OR":
            vi_tri += 1
            mau = min(mau, va())
        return mau

    try:
        mau = hoac()
        if vi_tri == len(the):
            return mau
    except ValueError:
        pass
    return DO if CAM_AI.search(re.sub(r"[\W_]+", " ", bieu_thuc.lower())) else VANG


def doc_chinh_sach(tep):
    mac_dinh = {"thu_muc_nhung": THU_MUC_NHUNG, "do_them": [], "ngoai_le": []}
    if tep is None:
        return mac_dinh
    try:
        du_lieu = json.loads(tep.read_text(encoding="utf-8"))
        if not isinstance(du_lieu, dict) or not du_lieu.keys() <= mac_dinh.keys():
            raise ValueError("chỉ nhận các khóa " + ", ".join(mac_dinh))
        if not all(isinstance(v, list) for v in du_lieu.values()):
            raise ValueError("mỗi khóa phải là một danh sách")
        can = {"duong_dan", "giay_phep", "van_tay", "ly_do", "nguoi_duyet", "het_han"}
        for muc in du_lieu.get("ngoai_le", []):
            if not isinstance(muc, dict) or muc.keys() != can or not all(isinstance(v, str) and v.strip() for v in muc.values()):
                raise ValueError("ngoại lệ phải có đủ và chỉ có: " + ", ".join(sorted(can)))
            datetime.date.fromisoformat(muc["het_han"])
    except (OSError, ValueError) as loi:
        raise LoiDauVao(f"Chính sách không đọc được: {loi}") from loi
    return mac_dinh | du_lieu


def liet_ke(goc):
    """Trả {đường dẫn: (mode, mã đối tượng)} từ chỉ mục git."""
    try:
        ra = subprocess.run(["git", "-C", str(goc), "ls-files", "-s", "-z"], capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as loi:
        raise LoiDauVao("Không đọc được chỉ mục git ở gốc kho.") from loi
    tep = {}
    for muc in ra.decode("utf-8", "surrogateescape").split("\0"):
        if muc:
            dau, duong_dan = muc.split("\t", 1)
            mode, ma, _ = dau.split()
            tep[duong_dan] = (mode, ma)
    if not tep:
        raise LoiDauVao("Kho không có tệp nào được git theo dõi, có thể sai gốc kho.")
    return tep


def la_ten_giay_phep(duong_dan):
    p = PurePosixPath(duong_dan)
    if p.suffix.lower() in DUOI_MA:
        return False
    return p.parent.name == "LICENSES" or TEN_GIAY_PHEP.fullmatch(p.name) is not None


def doc_manifest(duong_dan, noi_dung):
    """Sinh (đường dẫn, biểu thức hoặc None nếu thiếu, chuỗi để lấy vân tay)."""
    p = PurePosixPath(duong_dan)
    o_goc = len(p.parts) == 1
    if p.name == "package.json":
        d = json.loads(noi_dung)
        gp = d.get("license", d.get("licenses"))
        if gp is None and (o_goc or d.get("private") is True):
            return
        yield duong_dan, gop_npm(gp), f"{d.get('name')}|{gp}"
    elif p.name in ("package-lock.json", "npm-shrinkwrap.json"):
        for khoa, goi in json.loads(noi_dung).get("packages", {}).items():
            if "node_modules/" in khoa and not goi.get("link"):
                ten = f"{goi.get('name') or khoa.rsplit('node_modules/', 1)[1]}@{goi.get('version')}"
                gp = goi.get("license")
                yield f"{duong_dan}#{ten}", gop_npm(gp), f"{ten}|{gp}|{goi.get('integrity')}"
    elif p.name in ("pyproject.toml", "Cargo.toml"):
        d = tomllib.loads(noi_dung)
        khoi = d.get("project") if p.name == "pyproject.toml" else d.get("package")
        if khoi is None:
            return
        gp = khoi.get("license")
        if isinstance(gp, dict):
            if "file" in gp:
                return  # Tệp được trỏ tới đi qua phép kiểm toàn văn.
            gp = gp.get("text")
        if gp is None and (o_goc or "license-file" in khoi or "license-files" in khoi):
            return
        yield duong_dan, gp if isinstance(gp, str) else None, f"{khoi.get('name')}|{gp}"


def gop_npm(gp):
    if isinstance(gp, dict):
        gp = gp.get("type")
    if isinstance(gp, list):
        phan = [gop_npm(x) for x in gp]
        return " AND ".join(f"({x})" for x in phan) if phan and all(phan) else None
    return gp if isinstance(gp, str) and gp.strip() else None


def quet(goc, chinh_sach):
    """Trả (danh sách mục, danh sách lưu ý). Mục = (màu, đường dẫn, giấy phép, vân tay)."""
    tep = liet_ke(goc)
    muc, luu_y = [], []

    def them(mau, duong_dan, giay_phep, van_tay):
        ma = re.findall(r"[^\s()]+", giay_phep)
        if any(fnmatch.fnmatchcase(m.upper(), mau_do.upper()) for m in ma for mau_do in chinh_sach["do_them"]):
            mau = DO
        muc.append((mau, duong_dan, giay_phep, van_tay))

    co_spdx = set()
    for duong_dan, (mode, ma) in tep.items():
        if mode == "160000":
            them(VANG, duong_dan, "submodule-chưa-đọc", bam(ma))
            continue
        if mode == "120000":
            if la_ten_giay_phep(duong_dan):
                them(VANG, duong_dan, "liên-kết-tượng-trưng", bam(ma))
            continue
        try:
            tho = (goc / duong_dan).read_bytes()
        except OSError as loi:
            raise LoiDauVao(f"Không đọc được {sach(duong_dan)}") from loi
        van_ban = tho.decode("utf-8", "replace")
        ten = PurePosixPath(duong_dan).name
        if la_ten_giay_phep(duong_dan):
            mau, giay_phep = xep_van_ban(van_ban)
            them(mau, duong_dan, giay_phep, bam(tho))
            continue
        if TEN_THONG_BAO.fullmatch(ten) and co_cam_ai(van_ban):
            them(DO, duong_dan, "loại-trừ-AI", bam(tho))
        for bieu_thuc in DAU_SPDX.findall("\n".join(van_ban[:8192].splitlines()[:30])):
            co_spdx.add(duong_dan)
            them(xep_bieu_thuc(bieu_thuc), duong_dan, bieu_thuc, bam(f"{duong_dan}|{bieu_thuc}"))
        try:
            for noi, gp, goc_van_tay in doc_manifest(duong_dan, van_ban):
                them(VANG if gp is None else xep_bieu_thuc(gp), noi, gp or "không-khai-giấy-phép", bam(goc_van_tay))
            if ten == "package-lock.json" and "packages" not in json.loads(van_ban):
                luu_y.append(f"{duong_dan}: khóa npm đời cũ không ghi giấy phép")
        except (ValueError, AttributeError, TypeError, RecursionError):
            them(VANG, duong_dan, "manifest-hỏng", bam(tho))
        if KHOA_CHUA_DOC.fullmatch(ten):
            luu_y.append(f"{duong_dan}: tệp này không ghi giấy phép của phụ thuộc")

    # Mỗi thành phần nằm ngay dưới thư mục nhúng phải tự mang giấy phép.
    thanh_phan = {}
    for duong_dan in tep:
        phan = PurePosixPath(duong_dan).parts
        cho = next((i for i, x in enumerate(phan[:-1]) if x.lower() in chinh_sach["thu_muc_nhung"]), None)
        if cho is not None:
            thanh_phan.setdefault("/".join(phan[:cho + 2]), []).append(duong_dan)
    for goc_tp, ds in thanh_phan.items():
        if ds == [goc_tp]:
            du = (goc_tp in co_spdx or la_ten_giay_phep(goc_tp) or tep[goc_tp][0] == "160000"
                  or PurePosixPath(goc_tp).name.lower() in ("readme.md", ".gitkeep"))
        else:
            du = any(la_ten_giay_phep(d) and str(PurePosixPath(d).parent) in (goc_tp, goc_tp + "/LICENSES") for d in ds)
        if not du:
            van_tay = bam("\n".join(f"{d}|{tep[d][1]}" for d in sorted(ds)))
            them(VANG, goc_tp, "nhúng-thiếu-giấy-phép", van_tay)
    return muc, luu_y


def sach(chu):
    """Tên tệp là dữ liệu lạ: không cho nó xuống dòng để giả lệnh của GitHub Actions."""
    return "".join(c if c.isprintable() else f"\\u{ord(c):04x}" for c in chu)


def main(doi_so=None):
    for luong in (sys.stdout, sys.stderr):
        luong.reconfigure(encoding="utf-8", errors="backslashreplace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("goc", nargs="?", default=".", type=Path)
    p.add_argument("--chinh-sach", type=Path, help="mặc định: giay-phep.json ở gốc kho nếu có")
    a = p.parse_args(doi_so)
    try:
        tep_cs = a.chinh_sach or (a.goc / "giay-phep.json")
        chinh_sach = doc_chinh_sach(tep_cs if a.chinh_sach or tep_cs.exists() else None)
        muc, luu_y = quet(a.goc, chinh_sach)
    except LoiDauVao as loi:
        print(f"LỖI: {loi}", file=sys.stderr)
        return 2
    hom_nay = datetime.date.today()
    chan = 0
    da_dung = set()
    for mau, duong_dan, giay_phep, van_tay in sorted(set(muc), key=lambda m: (-m[0], m[1:])):
        if mau == XANH:
            continue
        ket = "CHẶN"
        for i, nl in enumerate(chinh_sach["ngoai_le"]):
            if (nl["duong_dan"], nl["giay_phep"], nl["van_tay"]) == (duong_dan, giay_phep, van_tay):
                da_dung.add(i)
                if mau == DO:
                    ket = "CHẶN (đỏ không nhận ngoại lệ)"
                elif datetime.date.fromisoformat(nl["het_han"]) < hom_nay:
                    ket = "CHẶN (ngoại lệ hết hạn)"
                else:
                    ket = "qua nhờ ngoại lệ"
        chan += ket.startswith("CHẶN")
        print(f"[{NHAN[mau]}] {ket}: {sach(duong_dan)} | {sach(giay_phep)} | vân tay {van_tay}")
    for i, nl in enumerate(chinh_sach["ngoai_le"]):
        if i not in da_dung:
            print(f"[lưu ý] Ngoại lệ không còn khớp mục nào: {sach(nl['duong_dan'])}")
    for dong in luu_y:
        print(f"[lưu ý] CHƯA KIỂM {sach(dong)}")
    print(f"Đã xét {len(set(muc))} mục giấy phép, chặn {chan}.")
    return int(chan > 0)


if __name__ == "__main__":
    sys.exit(main())

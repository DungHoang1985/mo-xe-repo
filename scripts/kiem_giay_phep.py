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
import posixpath
import re
import subprocess
import sys
import tomllib
import unicodedata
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
    "068812c2f1ac0562ee97a8262a341546d9133bdb01517062591a184b6064466e": "Apache-2.0",
    "d3b761037b99e5cb84d7615d780e864d6d33a661f7613e225a5e78983311b5f9": "Apache-2.0",  # không kèm phụ lục
}
MA_XANH = {ma.upper() for ma in MAU_NGUYEN_VAN.values()}
# Ngoại lệ SPDX chỉ nới thêm quyền. Tên khác đứng sau WITH thì để người xem.
NGOAI_LE_SPDX = {"LLVM-EXCEPTION", "SWIFT-EXCEPTION"}
TIEU_DE = {
    "the mit license mit", "the mit license", "mit license", "the isc license", "isc license",
    "bsd 2 clause license", "bsd 3 clause license", "bsd zero clause license",
    "zero clause bsd license",
}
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
    ("noderivatives", "CC-BY-ND"),
    ("attribution sharealike", "CC-BY-SA"),
    ("permission is hereby granted free of charge", "MIT-sửa-đổi"),
    ("redistribution and use in source and binary forms", "BSD-sửa-đổi"),
    ("apache license", "Apache-sửa-đổi"),
)
COMMONS_CLAUSE = "Commons-Clause"
# Tên đủ và tên tắt lấy từ chính bảng trên, so trọn từ, để nhận ra khi nó đứng ở chỗ tên người trong dòng bản quyền.
TEN_HAN_CHE = re.compile(r"\b(?:" + "|".join(
    re.sub("[ -]", " ?", ten.lower())
    for cap in [(COMMONS_CLAUSE,), *DOAN_TEN] if "sửa-đổi" not in cap[-1] for ten in cap
) + r")(?: ?v?\d\w*)?\b")
CAM_AI = re.compile(r"\b(?:mitnc|no (?:claude|anthropic|openai|ai|llm)|excluded party)\b")
NHA_AI = re.compile(r"\b(?:anthropic|claude|openai|chatgpt|gemini|copilot)\b")
TU_LOAI_TRU = re.compile(r"\b(?:except|exclud\w*|prohibit\w*|forbid\w*|barred|banned|denied|not permitted|no license)\b")

# Dòng bản quyền là phần duy nhất được khác mẫu. Máy không phân biệt chắc tên riêng với mệnh đề viết hoa từng chữ,
# nên chỉ dạng "năm + một tên ngắn" tự qua. Mọi dạng khác được in nguyên dòng để người xem.
DONG_LA = "dòng-bản-quyền-lạ"
# Các biểu thức dưới chỉ nhận dấu cách, vì bo_dau_dong() đã gộp tab về dấu cách. Dùng \s là nuốt mất ký tự ẩn.
DAU_BAN_QUYEN = re.compile(r"(?:copyright ?)?(?:\(c\)|©) ?(?=\S)|copyright (?=\S)", re.I)
NAM = re.compile(r"^\d{3}[\dx](?: ?(?:[-–,]|to) ?(?:\d{3}[\dx]|present|now))*[-–]?,? ", re.I)
MAU_TRONG = re.compile(r"[\[{<](?:yyyy|year)[\]}>],? [\[{<](?:fullname|name of copyright owner)[\]}>]", re.I)
GIU_QUYEN = re.compile(r"[.,;]? ?all rights reserved\.?$", re.I)
LIEN_KET_MD = re.compile(r"\[([^\[\]]+)\]\((https?://[^\s()]+)\)")
DIA_CHI = re.compile(r" [<(]?(?:https?://[^\s<>()]+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+)[>)]?(?=[.,]?(?: |$))"
                     r"| \((?:@?[\w-]+|[\w-]+(?:\.[\w-]+)+(?:/[\w./-]*)?)\)", re.I)
MOT_TEN = re.compile(
    r"(?:the |(?:dr|prof|mrs?|ms)\.? |công ty (?:tnhh |cp |cổ phần )?)?"
    r"(?P<ten>[^\s,;:()]+(?: [^\s,;:()]+){0,6}?)"
    r"(?:,? (?:inc|ltd|limited|llc|corp|corporation|co|company|gmbh|pty|plc|pbc|ag|ab|s\.a|b\.v|jr|sr)\b\.?){0,2}"
    r"(?:,? (?:and|&) (?:(?:the|all|other|its|individual) ){0,2}(?:(?P<nhom>[^\s,;:()]+) )?(?:contributors|authors|affiliates)"
    r"| (?:contributors|authors|developers|team|project))?[.,]?", re.I)
TU_TEN = re.compile(r"[^\W_](?:[\w'’.&/+-]*[^\W_])?|&|[^\W\d_]\.")
TIEU_TU = {"de", "da", "di", "du", "la", "le", "van", "von", "der", "den", "dos", "of", "y", "e"}
# Dòng nguyên văn rất phổ biến đã duyệt sẵn, viết sau khi bỏ năm và dấu câu. Tên hãng AI chỉ qua khi đúng tên pháp nhân.
DONG_DUYET_SAN = {
    "meta platforms inc and affiliates", "facebook inc and its affiliates", "node js contributors",
    "joyent inc and other node contributors", "openjs foundation and other contributors",
    "the regents of the university of california", "python software foundation",
    "anthropic", "anthropic pbc", "openai", "openai inc", "openai opco llc",
}
# Lớp phụ. Không nối dài danh sách này: mệnh đề lọt qua là giới hạn đã ghi, và được in ở mức lưu ý.
TU_DIEU_KHOAN = re.compile(
    r"\b(?:no|not|non\w*|must|only|except\w*|unless|shall|without|exclud\w*|prohibit\w*|forbid\w*|ban|bans|banned"
    r"|barred|deny|denied|denies|restrict\w*|requir\w*|commercial\w*|personal|permi\w+|grants|granted|allow\w*"
    r"|sell\w*|resale|distribut\w*|us(?:e|es|ed|ing|age)|licen[cs]e[sd]?)\b", re.I)
# Dấu câu bị bỏ khi so. Ký tự khác, kể cả ký tự ẩn, được giữ lại nên làm lệch mã.
DAU_CAU = re.compile(r"[ \t\r\n\f\u00a0!-/:-@\[-`{-~‘’“”–—•·…©®™]+")

DUOI_MA = {".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".yml", ".yaml", ".toml", ".cs", ".go",
           ".rs", ".rb", ".java", ".ps1", ".sh", ".css", ".png", ".svg"}
TEN_GIAY_PHEP = re.compile(r"(?:(?:un)?licen[cs]es?|copying)(?:[-_. ].*)?|.*[-_. ]licen[cs]e", re.I)
TEN_TAC_GIA = re.compile(r"(?:authors|contributors)(?:\..*)?", re.I)
TEN_THONG_BAO = re.compile(r"(?:notice|third[-_ ]?party.*)(?:\..*)?", re.I)
# Khối chú thích nhiều dòng theo loại tệp. Loại không có ở đây thì chỉ nhận chú thích có dấu ở đầu dòng.
# Kèm phần bị bỏ qua khi tìm dấu mở: chuỗi đóng trên cùng dòng, và chú thích "//" (CSS không có loại này).
# Hai phần đó chỉ được bỏ qua khi chắc chắn, xem con_mo_khoi().
CHUOI = r""""(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`"""
KHOI_CHU_THICH = {
    ".ps1": ("<#", "#>", re.compile(r""""[^"]*"|'[^']*'|<#""")), ".css": ("/*", "*/", re.compile(CHUOI + r"|/\*")),
} | dict.fromkeys(
    (".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".java", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".go", ".rs",
     ".scss", ".less", ".swift", ".kt", ".php"), ("/*", "*/", re.compile(CHUOI + r"|//.*|/\*")))
# Đứng trước "//" hay dấu nháy trên cùng dòng thì có thể đang ở trong regex hoặc chữ JSX.
TRUOC_KHONG_CHAC = re.compile(r"[/<]")
# Đứng giữa "//" và "/*" thì "//" có thể là chữ thường, và ký tự này đưa về lại mã: hết chuỗi nhiều dòng, hết url(...),
# hết chữ JSX.
VE_LAI_MA = re.compile(r"""["'`){<]""")
DUOI_TAI_LIEU = {".md", ".rst", ".adoc", ".txt", ".html"}
DAU_SPDX = re.compile(r"([\s/#*;<!%-]*)SPDX-License-Identifier:\s*(.+?)\s*(?:\*/|-->|#\})?\s*", re.I)
KHOA_CHUA_DOC = re.compile(
    r"requirements.*\.txt|poetry\.lock|uv\.lock|pipfile\.lock|yarn\.lock|pnpm-lock\.yaml|cargo\.lock|go\.sum", re.I)
THU_MUC_NHUNG = ["vendor", "vendors", "third_party", "third-party", "external"]


class LoiDauVao(Exception):
    pass


def bam(du_lieu):
    if isinstance(du_lieu, str):
        du_lieu = du_lieu.encode("utf-8")
    return hashlib.sha256(du_lieu.replace(b"\r\n", b"\n")).hexdigest()


def bo_dau_dong(dong):
    """Bỏ dấu chú thích, dấu đầu dòng và gộp dấu cách, tab, dấu cách không ngắt dòng. Ký tự ẩn được giữ nguyên."""
    return re.sub(r"[ \t\u00a0]+", " ", dong).lstrip(" \r*#>").rstrip(" \r*")


def chu_so_huu(dong):
    """Phần còn lại của dòng bản quyền sau khi bỏ chữ Copyright và năm. Vân tay duyệt tính trên phần này."""
    dong = LIEN_KET_MD.sub(r"\1 \2", unicodedata.normalize("NFC", bo_dau_dong(dong)))
    dong = dong[DAU_BAN_QUYEN.match(dong).end():]
    return dong if MAU_TRONG.fullmatch(dong) else NAM.sub("", dong, count=1)


def ban_quyen_don_gian(dong):
    """Chỉ nhận một tên ngắn, hoặc dòng nguyên văn đã duyệt sẵn."""
    if co_ky_tu_an(dong):  # xét trên dòng thô, trước mọi biểu thức tách
        return False
    chu = chu_so_huu(dong)
    if MAU_TRONG.fullmatch(chu):
        return True
    chu = GIU_QUYEN.sub("", chu)
    ten_tron = bo_dau_cau(chu)
    if ten_tron in DONG_DUYET_SAN:
        return True
    if len(chu) > 120 or TU_DIEU_KHOAN.search(chu) or NHA_AI.search(ten_tron):
        return False
    if TEN_HAN_CHE.search(ten_tron):
        return False
    # Chữ Hán, Ả Rập… không có hoa thường nên không phân biệt được tên với mệnh đề: để người xem.
    if any(unicodedata.category(c) in ("Lo", "Lm") for c in chu):
        return False
    m = MOT_TEN.fullmatch(DIA_CHI.sub("", chu, count=2).strip(" "))
    if not m:
        return False
    tu = m["ten"].split(" ")
    if sum(t not in TIEU_TU for t in tu) > 4:
        return False
    # Tên một từ được viết thường vì nhiều người ghi tên tài khoản.
    dung = all(t[0].isupper() or t[0].isdigit() or t in TIEU_TU | {"&"} for t in tu) or (len(tu) == 1 and tu[0][0].islower())
    return dung and all(TU_TEN.fullmatch(t) for t in tu + [m["nhom"] or "X"])


def bo_dau_cau(chu):
    return " ".join(DAU_CAU.sub(" ", chu.lower().replace("https://", "http://")).split(" ")).strip(" ")


def tach_ban_quyen(van_ban):
    """Trả (thân đã chuẩn hóa để so, các dòng bản quyền, phần thô còn lại).

    Dòng bản quyền chỉ được tách ở đầu tệp và ở đúng một chỗ trong phụ lục Apache. Nằm chỗ khác thì nó thuộc thân
    và làm lệch mã.
    """
    than, ban_quyen, con_lai, o_dau = [], [], [], True
    for dong in van_ban.removeprefix("\ufeff").split("\n"):
        chu = bo_dau_cau(re.sub(r"^[ \t]*(?:\d\.|[-*•])[ \t]+", "", dong))  # số thứ tự, gạch đầu dòng
        phu_luc = not o_dau and than[-1] == "identification within third party archives"
        if (o_dau or phu_luc) and DAU_BAN_QUYEN.match(bo_dau_dong(dong)):
            ban_quyen.append(dong.strip(" \t\r"))
            than += ["<bản quyền>"] if phu_luc else []
            continue
        con_lai.append(dong)
        if chu and not (o_dau and (chu in TIEU_DE or chu == "all rights reserved")):
            o_dau = False
            than.append(chu)
    return " ".join(than), ban_quyen, "\n".join(con_lai)


def co_cam_ai(van_ban):
    """Xét cả dòng bản quyền, nhưng xét riêng từng dòng: Apache-2.0 của một hãng AI cũng có chữ "except" ở thân."""
    ban_quyen, than = [], []
    for dong in van_ban.split("\n"):
        (ban_quyen if DAU_BAN_QUYEN.match(bo_dau_dong(dong)) else than).append(dong)
    return bool(CAM_AI.search(bo_dau_cau(van_ban))
                or any(NHA_AI.search(x) and TU_LOAI_TRU.search(x) for x in map(bo_dau_cau, ["\n".join(than), *ban_quyen])))


def doan_ten(chu, bo_qua=()):
    """Tên xuất hiện sớm nhất: MPL và GPL có nhắc AGPL ở giữa bài. Chỉ để gọi tên, không cho qua."""
    if "commons clause" in chu:
        return COMMONS_CLAUSE
    thay = [(chu.find(mau), ten) for mau, ten in DOAN_TEN if mau in chu and not ten.endswith(bo_qua)]
    return min(thay)[1] if thay else None


def co_ky_tu_an(van_ban):
    return any(unicodedata.category(c) in ("Cf", "Cc", "Zl", "Zp") or c in "\u115f\u1160\u2800\u3164\uffa0"
               or "\ufe00" <= c <= "\ufe0f" for c in set(van_ban.removeprefix("\ufeff")) - set("\t\r\n\f"))


def xep_van_ban(tho):
    """Trả (màu, tên, lý do, các dòng bản quyền). Danh sách dòng chỉ có khi thân khớp nguyên văn."""
    try:
        van_ban, utf8 = tho.decode("utf-8"), True
    except UnicodeDecodeError:
        try:
            van_ban, utf8 = tho.decode("cp1252"), False  # tệp cũ có chữ © hoặc tên châu Âu
        except UnicodeDecodeError:
            return VANG, "không-nhận-ra", "không đọc được bảng mã, cần UTF-8", []
    if co_cam_ai(van_ban):
        return DO, "loại-trừ-AI", "có điều khoản nhắm vào AI hoặc hãng AI", []
    than, ban_quyen, con_lai = tach_ban_quyen(van_ban)
    ma = MAU_NGUYEN_VAN.get(bam(than))
    if ma and (utf8 or con_lai.isascii()):
        return XANH, ma, "", ban_quyen
    if ma:
        return VANG, ma + "-lẫn-byte-lạ", "không phải UTF-8, có byte lạ ngoài dòng bản quyền", []
    return VANG, doan_ten(than) or "không-nhận-ra", (
        "có ký tự ẩn" if co_ky_tu_an(van_ban) else "không khớp nguyên văn mẫu đã biết"), []


def con_mo_khoi(dong, dang_mo, khoi):
    """Hết dòng này thì khối chú thích còn mở không. Dấu mở nằm trong chuỗi, như "src/**/*.js", không tính.

    Máy chỉ đọc từng dòng nên không phân biệt hết được chú thích "//" và chuỗi với regex, url(...) không nháy, chữ JSX.
    Khi không chắc thì mọi dấu mở đều tính: thà chặn nhầm còn hơn để lọt một khai báo.
    """
    mo, dong_khoi, mau = khoi
    vi_tri = 0
    truoc = ""  # phần mã đã đi qua, không gồm chuỗi và chú thích
    while True:
        if dang_mo:
            het = dong.find(dong_khoi, vi_tri)
            if het < 0:
                return True
            dang_mo, vi_tri = False, het + len(dong_khoi)
        m = mau.search(dong, vi_tri)
        if not m:
            return False
        truoc += dong[vi_tri:m.start()]
        dang_mo, vi_tri = m[0] == mo, m.end()
        cuoi = dong.rfind(mo)
        if mo == "/*" and not dang_mo and cuoi >= m.start() and (
                TRUOC_KHONG_CHAC.search(truoc) or (m[0].startswith("//") and VE_LAI_MA.search(dong, m.start(), cuoi))):
            return dong.find(dong_khoi, cuoi + len(mo)) < 0


def tim_spdx(duong_dan, van_ban):
    """Sinh (số dòng, biểu thức). Tài liệu và chuỗi trong mã chỉ nhắc tới SPDX thì không phải khai báo."""
    duoi = PurePosixPath(duong_dan).suffix.lower()
    tai_lieu = duoi in DUOI_TAI_LIEU
    khoi = KHOI_CHU_THICH.get(duoi)
    trong_khoi = trong_chu_thich = False
    for so, dong in enumerate(van_ban.split("\n"), 1):
        if tai_lieu and dong.lstrip().startswith(("```", "~~~")):
            trong_khoi = not trong_khoi
        m = DAU_SPDX.fullmatch(dong)
        if m and not trong_khoi and (so <= 30 or trong_chu_thich or (m[1].strip() and not tai_lieu)):
            yield so, m[2]
        if khoi and (khoi[0] in dong or trong_chu_thich):
            trong_chu_thich = con_mo_khoi(dong, trong_chu_thich, khoi)


def trung_mau_do(ma, do_them):
    return any(fnmatch.fnmatchcase(ma.upper(), mau.upper()) for mau in do_them)


def xep_bieu_thuc(bieu_thuc, do_them=()):
    """Xét chính sách ở từng vế SPDX. OR lấy vế tốt nhất, AND lấy vế xấu nhất."""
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
        ngoai_le = None
        if xem() == "WITH":
            vi_tri += 1
            ngoai_le = xem()
            if ngoai_le in (None, "(", ")", "AND", "OR", "WITH"):
                raise ValueError
            vi_tri += 1
        if (CAM_AI.search(bo_dau_cau(f"{ma} {ngoai_le}")) or trung_mau_do(ma, do_them)
                or (ngoai_le is not None and trung_mau_do(ngoai_le, do_them))):
            return DO
        return XANH if ma in MA_XANH and (ngoai_le is None or ngoai_le in NGOAI_LE_SPDX) else VANG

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
    except (ValueError, RecursionError):  # lồng quá sâu cũng là không đọc được
        pass
    if CAM_AI.search(bo_dau_cau(bieu_thuc)) or any(trung_mau_do(m, do_them) for m in the if m not in ("(", ")")):
        return DO
    return VANG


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
            if muc["duong_dan"] == "*" and muc["giay_phep"] != DONG_LA:
                raise ValueError(f'đường dẫn "*" chỉ dùng được cho {DONG_LA}')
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
                return
            gp = gp.get("text")
        if gp is None and (o_goc or tep_duoc_tro(duong_dan, noi_dung)):
            return
        yield duong_dan, gp if isinstance(gp, str) else None, f"{khoi.get('name')}|{gp}"


def tep_duoc_tro(duong_dan, noi_dung):
    """Các tệp mà pyproject.toml, Cargo.toml trỏ tới: [(đường dẫn hoặc mẫu tính từ gốc kho, có phải giấy phép chính)]."""
    ten = PurePosixPath(duong_dan).name
    if ten not in ("pyproject.toml", "Cargo.toml"):
        return []
    d = tomllib.loads(noi_dung)
    khoi = d.get("project" if ten == "pyproject.toml" else "package") or {}
    gp = khoi.get("license")
    nhieu = khoi.get("license-files") or []
    nhieu = nhieu if isinstance(nhieu, list) else [x for v in nhieu.values() for x in v]
    ds = [(gp.get("file") if isinstance(gp, dict) else None, True), (khoi.get("license-file"), True)] + [(x, False) for x in nhieu]
    return [(posixpath.normpath(posixpath.join(posixpath.dirname(duong_dan), x)), chinh) for x, chinh in ds if isinstance(x, str)]


def gop_npm(gp):
    if isinstance(gp, dict):
        gp = gp.get("type")
    if isinstance(gp, list):
        phan = [gop_npm(x) for x in gp]
        return " AND ".join(f"({x})" for x in phan) if phan and all(phan) else None
    return gp if isinstance(gp, str) and gp.strip() else None


def quet(goc, chinh_sach):
    """Trả (danh sách mục, danh sách lưu ý). Mục = (màu, đường dẫn, giấy phép, vân tay, lý do)."""
    tep = liet_ke(goc)
    muc, luu_y, tu_qua = [], [], {}
    do_them = chinh_sach["do_them"]

    def them(mau, duong_dan, giay_phep, van_tay, ly_do=""):
        ma = re.findall(r"[^\s()]+", giay_phep)
        if any(trung_mau_do(m, do_them) for m in ma):
            mau = DO
        muc.append((mau, duong_dan, giay_phep, van_tay, ly_do))

    def them_bieu_thuc(duong_dan, bieu_thuc, van_tay, ly_do=""):
        mau = xep_bieu_thuc(bieu_thuc, do_them)
        muc.append((mau, duong_dan, bieu_thuc, van_tay, ly_do))

    def them_van_ban(duong_dan, tho):
        mau, giay_phep, ly_do, ban_quyen = xep_van_ban(tho)
        them(mau, duong_dan, giay_phep, bam(tho), ly_do)
        for dong in ban_quyen:
            if ban_quyen_don_gian(dong):
                tu_qua.setdefault(dong, set()).add(duong_dan)
            else:
                them(VANG, duong_dan, DONG_LA, bam(f"{DONG_LA}|{chu_so_huu(dong)}"), dong)

    def doc(duong_dan):
        try:
            return (goc / duong_dan).read_bytes()
        except OSError as loi:
            raise LoiDauVao(f"Không đọc được {sach(duong_dan)}") from loi

    co_spdx = set()
    for duong_dan, (mode, ma) in tep.items():
        if mode == "160000":
            them(VANG, duong_dan, "submodule-chưa-đọc", bam(ma))
            continue
        if mode == "120000":
            if la_ten_giay_phep(duong_dan):
                them(VANG, duong_dan, "liên-kết-tượng-trưng", bam(ma))
            continue
        tho = doc(duong_dan)
        ten = PurePosixPath(duong_dan).name
        if la_ten_giay_phep(duong_dan):
            them_van_ban(duong_dan, tho)
            continue
        van_ban = tho.decode("utf-8", "replace")
        if TEN_THONG_BAO.fullmatch(ten):
            if co_cam_ai(van_ban):
                them(DO, duong_dan, "loại-trừ-AI", bam(tho), "có điều khoản nhắm vào AI hoặc hãng AI")
            elif khac := doan_ten(bo_dau_cau(van_ban), "-sửa-đổi"):
                them(VANG, duong_dan, khac, bam(tho), "tệp thông báo có nhắc giấy phép này")
        if b"spdx-license-" in tho.lower():
            for so, bieu_thuc in tim_spdx(duong_dan, van_ban):
                co_spdx.add(duong_dan)
                them_bieu_thuc(duong_dan, bieu_thuc, bam(f"{duong_dan}|{bieu_thuc}"), f"khai SPDX ở dòng {so}")
        try:
            for noi, gp, goc_van_tay in doc_manifest(duong_dan, van_ban):
                if not gp:
                    them(VANG, noi, "không-khai-giấy-phép", bam(goc_van_tay))
                else:
                    them_bieu_thuc(noi, gp, bam(goc_van_tay))
            for tro, chinh in tep_duoc_tro(duong_dan, van_ban):
                co = [d for d in tep if tep[d][0].startswith("100") and (d == tro if chinh else fnmatch.fnmatchcase(d, tro))]
                for d in co:
                    # Mẫu license-files thường kèm danh sách tác giả và thông báo; giấy phép chính thì luôn so toàn văn.
                    phu = any(m.fullmatch(PurePosixPath(d).name) for m in (TEN_THONG_BAO, TEN_TAC_GIA))
                    if chinh or not phu:
                        them_van_ban(d, doc(d))
                if not co and (chinh or not TEN_TAC_GIA.fullmatch(PurePosixPath(tro).name)):
                    them(VANG, duong_dan, "trỏ-tới-tệp-không-có", bam(f"{duong_dan}|{tro}"), tro)
            if ten == "package-lock.json" and "packages" not in json.loads(van_ban):
                luu_y.append(f"CHƯA KIỂM {duong_dan}: khóa npm đời cũ không ghi giấy phép")
        except (ValueError, AttributeError, TypeError, RecursionError):
            them(VANG, duong_dan, "manifest-hỏng", bam(tho))
        if KHOA_CHUA_DOC.fullmatch(ten):
            luu_y.append(f"CHƯA KIỂM {duong_dan}: tệp này không ghi giấy phép của phụ thuộc")

    # Mỗi thành phần nằm ngay dưới thư mục nhúng phải tự mang giấy phép.
    thanh_phan = {}
    for duong_dan in tep:
        phan = PurePosixPath(duong_dan).parts
        for i, x in enumerate(phan[:-1]):
            if x.lower() in chinh_sach["thu_muc_nhung"]:
                thanh_phan.setdefault("/".join(phan[:i + 2]), []).append(duong_dan)
    for goc_tp, ds in thanh_phan.items():
        if ds == [goc_tp]:
            du = (goc_tp in co_spdx or la_ten_giay_phep(goc_tp) or tep[goc_tp][0] == "160000"
                  or PurePosixPath(goc_tp).name.lower() in ("readme.md", ".gitkeep"))
        else:
            du = any(la_ten_giay_phep(d) and str(PurePosixPath(d).parent) in (goc_tp, goc_tp + "/LICENSES") for d in ds)
        if not du:
            van_tay = bam("\n".join(f"{d}|{tep[d][1]}" for d in sorted(ds)))
            them(VANG, goc_tp, "nhúng-thiếu-giấy-phép", van_tay)
    luu_y += [f"Dòng bản quyền tự cho qua ({len(noi)} tệp): {dong}" for dong, noi in sorted(tu_qua.items())]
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
    for mau, duong_dan, giay_phep, van_tay, ly_do in sorted(set(muc), key=lambda m: (-m[0], m[1:])):
        if mau == XANH:
            continue
        ket = "CHẶN"
        for i, nl in enumerate(chinh_sach["ngoai_le"]):
            if nl["duong_dan"] in (duong_dan, "*") and (nl["giay_phep"], nl["van_tay"]) == (giay_phep, van_tay):
                da_dung.add(i)
                if mau == DO:
                    ket = "CHẶN (đỏ không nhận ngoại lệ)"
                elif datetime.date.fromisoformat(nl["het_han"]) < hom_nay:
                    ket = "CHẶN (ngoại lệ hết hạn)"
                else:
                    ket = "qua nhờ ngoại lệ"
        chan += ket.startswith("CHẶN")
        print(f"[{NHAN[mau]}] {ket}: {sach(duong_dan)} | {sach(giay_phep)} | vân tay {van_tay}" + (f" | {sach(ly_do)}" if ly_do else ""))
    for i, nl in enumerate(chinh_sach["ngoai_le"]):
        if i not in da_dung:
            print(f"[lưu ý] Ngoại lệ không còn khớp mục nào: {sach(nl['duong_dan'])}")
    for dong in luu_y:
        print(f"[lưu ý] {sach(dong)}")
    print(f"Đã xét {len(set(muc))} mục giấy phép, chặn {chan}.")
    return int(chan > 0)


if __name__ == "__main__":
    sys.exit(main())

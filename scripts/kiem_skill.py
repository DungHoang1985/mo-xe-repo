"""Kiểm toàn vẹn thư mục skill: không gọi mạng, không chạy skill, chỉ dùng thư viện chuẩn.

    python -I scripts/kiem_skill.py kiem <gốc-skill> --ban-ke <tệp.json>
    python -I scripts/kiem_skill.py lap  <gốc-skill> --ban-ke <tệp.json> --phieu <mã> [--skill <tên> ...]
    python -I scripts/kiem_skill.py do-mo-ta <gốc-skill>

"kiem" và "do-mo-ta" không ghi gì. "lap" ghi mã mới cho đúng các skill được nêu; skill khác cũng đổi thì từ chối.
NHẮC không đổi mã thoát.
Mã thoát: 0 đạt, 1 có lỗi, 2 không kiểm được (sai đường dẫn, không có skill, tệp đổi khi đang đọc).
"""

import argparse
import difflib
import hashlib
import json
import os
import posixpath
import re
import stat
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

LUOC_DO = "mo-xe-repo/skill/v1"
DUOI_CHU = {"", ".md", ".txt", ".py", ".ps1", ".psm1", ".sh", ".bat", ".cmd", ".js", ".mjs", ".ts",
            ".json", ".yaml", ".yml", ".toml", ".ini", ".csv", ".html", ".css", ".xml"}

# Ẩn theo phân loại Unicode: định dạng, điều khiển, xuống dòng lạ. Thêm các chữ trống mà Unicode xếp loại khác.
NHOM_AN = {"Cf", "Cc", "Zl", "Zp"}
CHU_TRONG = set("\u034f\u115f\u1160\u17b4\u17b5\u180b\u180c\u180d\u180f\u2800\u3164\uffa0")
# Trong emoji, ký tự chọn kiểu, ký tự nối và thẻ cờ vùng là dùng bình thường.
HINH = "[\u00a9\u00ae\u203c\u2049\u2122\u2139\u2190-\u27ff\u2900-\u2bff\u3030\u303d\u3297\u3299\U0001f000-\U0001faff]"
# Chỉ các hình này đứng quanh ký tự nối trong chuỗi emoji chuẩn.
HINH_NOI = "[\u2194\u2195\u2620\u2640\u2642\u2695\u2696\u26a7\u26d3\u26f9\u2708\u2744\u2764\u27a1\u2b1b\U0001f000-\U0001faff]"
CO_VUNG = "|".join("".join(chr(0xE0000 + ord(c)) for c in ma) for ma in ("gbeng", "gbsct", "gbwls"))
EMOJI = re.compile(
    f"\U0001f3f4(?:{CO_VUNG})\U000e007f|[0-9#*][\ufe0e\ufe0f]\u20e3"
    f"|{HINH_NOI}\ufe0f?(?:\u200d{HINH_NOI}\ufe0f?)+|{HINH}[\ufe0e\ufe0f]?"
)


class LoiDauVao(Exception):
    pass


def sach(chu):
    return "".join(c if c.isprintable() else f"\\u{ord(c):04x}" for c in str(chu))


def tim_ky_tu_an(chu):
    """Trả {ký tự ẩn: vị trí đầu tiên}."""
    if chu.isascii() and chu.isprintable():
        return {}
    chu = EMOJI.sub(lambda m: "x" * len(m[0]), chu)
    an = {c for c in set(chu) - set("\t\n\r\f")
          if unicodedata.category(c) in NHOM_AN or c in CHU_TRONG
          or "\ufe00" <= c <= "\ufe0f" or "\U000e0000" <= c <= "\U000e0fff"}
    return {c: chu.index(c) for c in sorted(an)}


def la_lien_ket(tt):
    """Symlink, hoặc junction của Windows."""
    return stat.S_ISLNK(tt.st_mode) or bool(getattr(tt, "st_reparse_tag", 0) == 0xA0000003)  # IO_REPARSE_TAG_MOUNT_POINT


def dau_tep(tt):
    return tt.st_size, tt.st_mtime_ns, tt.st_ino


def doc_tep(duong_dan):
    truoc = os.stat(duong_dan)
    du_lieu = Path(duong_dan).read_bytes()
    if dau_tep(truoc) != dau_tep(os.stat(duong_dan)) or len(du_lieu) != truoc.st_size:
        raise LoiDauVao(f"Tệp đổi khi đang đọc, hãy chạy lại: {sach(duong_dan)}")
    return du_lieu


def duyet(goc):
    """Trả ({đường dẫn posix: bytes}, [(mã lỗi, chữ)], [__pycache__]). Không đi theo liên kết bên trong gốc."""
    tep, loi, dem = {}, [], []

    def di(thu_muc, tien_to, trong_dem=False):
        with os.scandir(thu_muc) as cac_muc:
            for muc in cac_muc:
                ten = tien_to + muc.name
                tt = os.lstat(muc.path)
                if la_lien_ket(tt):
                    loi.append(("lien-ket-tuong-trung", ten))
                elif trong_dem:
                    if not (stat.S_ISREG(tt.st_mode) and ten.endswith(".pyc")):
                        loi.append(("bo-dem", f"{ten}: __pycache__ chỉ được chứa tệp .pyc"))
                elif muc.name.lower() == ".git":
                    if tien_to:  # .git ở ngay gốc là của kho, không thuộc skill nào
                        loi.append(("git-trong-skill", ten))
                elif stat.S_ISDIR(tt.st_mode):
                    if muc.name == "__pycache__":
                        dem.append(ten)
                    di(muc.path, ten + "/", muc.name == "__pycache__")
                else:
                    tep[ten] = doc_tep(muc.path)

    try:
        di(goc, "")
    except OSError as l:
        raise LoiDauVao(f"Không đọc được {sach(l.filename or goc)}") from l
    return tep, loi, dem


def gom_skill(tep):
    """{thư mục skill: {đường dẫn trong skill: bytes}}. Tệp ngoài mọi skill không thuộc phạm vi."""
    thu_muc = sorted(posixpath.dirname(t) for t in tep if posixpath.basename(t) == "SKILL.md")
    if "" in thu_muc:
        raise LoiDauVao("Gốc skill chứa thẳng SKILL.md. Hãy trỏ vào thư mục cha.")
    if not thu_muc:
        raise LoiDauVao("Không thấy SKILL.md nào, có thể sai gốc skill.")
    return {d: {t[len(d) + 1:]: b for t, b in tep.items() if t.startswith(d + "/")} for d in thu_muc}


def mo_ta(tep_skill):
    """Bản kê một skill: các hàng [đường dẫn, số byte, SHA-256] xếp theo tên và một mã chung."""
    hang = [[t, len(b), hashlib.sha256(b).hexdigest()] for t, b in sorted(tep_skill.items())]
    return {"ma": ma_chung(hang), "tep": hang}


def ma_chung(hang):
    goi = json.dumps([LUOC_DO, hang], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(goi.encode("utf-8", "surrogatepass")).hexdigest()


def gia_tri(dong, i):
    """Đọc giá trị một khóa cấp một. Trả (chuỗi, lỗi). Chỉ nhận tập con YAML mà SKILL.md cần."""
    tho = dong[i].split(":", 1)[1].strip()
    tiep = []
    for d in dong[i + 1:]:
        if d.strip() and not d[0].isspace():
            break
        tiep.append(d.strip())
    if re.fullmatch(r"[|>][-+]?", tho):
        return " ".join(x for x in tiep if x), None
    chu = " ".join(x for x in [tho, *tiep] if x)
    if chu[:1] == '"':
        try:
            return str(json.loads(chu)), None
        except ValueError:
            return chu, "chuỗi nháy kép không hợp lệ"
    if chu[:1] == "'":
        if re.fullmatch(r"'(?:[^']|'')*'", chu):
            return chu[1:-1].replace("''", "'"), None
        return chu, "chuỗi nháy đơn không hợp lệ"
    if chu[:1] and chu[0] in "[]{}&*!%@`|>#,?-":
        return chu, "ký tự đầu có nghĩa riêng trong YAML, cần đặt trong nháy"
    if re.search(r":(?:\s|$)|\s#", chu):
        return chu, "có dấu hai chấm hoặc dấu thăng mà không đặt trong nháy"
    return chu, None


def doc_frontmatter(chu):
    """Trả (các dòng, {khóa cấp một: số dòng}, [lỗi cấu trúc])."""
    dong, thay, loi = chu.lstrip("\ufeff").splitlines(), {}, []
    if not dong or dong[0].rstrip() != "---":
        return [], thay, ["dòng đầu không phải ---"]
    het = next((i for i, d in enumerate(dong[1:], 1) if d.rstrip() == "---"), None)
    if het is None:
        return [], thay, ["thiếu dòng --- đóng"]
    dong = dong[1:het]
    for i, d in enumerate(dong):
        if not d.strip() or d[0].isspace() or d[0] == "#" or d.startswith("- "):
            continue
        m = re.match(r"([A-Za-z_][\w-]*):(?:\s|$)", d)
        if not m:
            loi.append(f"dòng {i + 2} không có dạng khóa: giá trị")
        elif m[1] in thay:
            loi.append(f"khóa {m[1]} lặp lại")
        else:
            thay[m[1]] = i
    return dong, thay, loi


def kiem_frontmatter(ten_skill, chu):
    dong, thay, loi_cau_truc = doc_frontmatter(chu)
    yield from (("frontmatter", x) for x in loi_cau_truc)
    if not dong and loi_cau_truc:
        return
    for khoa, tran in (("name", 64), ("description", 1024)):
        gt, loi = gia_tri(dong, thay[khoa]) if khoa in thay else ("", None)
        if loi:
            yield "frontmatter", f"{khoa}: {loi}"
        elif not gt:
            yield "frontmatter", f"thiếu {khoa}"
        elif len(gt) > tran:
            yield "frontmatter", f"{khoa} dài {len(gt)} ký tự, trần {tran}"
        elif khoa == "name" and (gt != posixpath.basename(ten_skill) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", gt)):
            yield "frontmatter", "name phải trùng tên thư mục và chỉ gồm a-z, 0-9, gạch nối đơn"


# Trường mà Claude Code đọc, theo tài liệu ngày 22/12/2026. Trường khác bị bỏ qua mà không báo.
# https://code.claude.com/docs/en/skills (skill, command), /sub-agents (agent), /memory (rule)
TRUONG_SKILL = set("""name description when_to_use argument-hint arguments disable-model-invocation user-invocable allowed-tools
    disallowed-tools model effort context agent background hooks paths shell metadata license compatibility""".split())
TRUONG = {
    "skill": TRUONG_SKILL,
    "commands": TRUONG_SKILL - {"name", "paths"},
    "agents": set("""name description tools disallowedTools model permissionMode maxTurns autoCompactWindow skills mcpServers hooks memory
        background omitClaudeMd effort isolation color initialPrompt experimental""".split()),
    "rules": {"paths"},
}
BAT_TAT = dict.fromkeys(("true", "yes", "on", "1"), True) | dict.fromkeys(("false", "no", "off", "0"), False)
MO_TOANG = {"Bash", "Bash(*)", "Write(*)", "Edit(*)"}
MOT_CONG_CU = re.compile(r"[^\s,()]+(?:\([^()]*\))?")


class KhongDocDuoc(Exception):
    pass


def tach_truong(dong, thay, khoa):
    """Trả (phần sau dấu hai chấm, các dòng thô bên dưới cho tới khóa kế tiếp)."""
    i = thay[khoa]
    return dong[i].split(":", 1)[1].strip(), dong[i + 1:min((n for n in thay.values() if n > i), default=len(dong))]


def doc_chuoi(dong, thay, khoa):
    """Đọc một chuỗi. Danh sách, rỗng, null hay dạng nào không chắc thì KhongDocDuoc, không đoán."""
    tho, khoi = tach_truong(dong, thay, khoa)
    if tho[:1] in ("|", ">"):
        # Chỉ nhận một đoạn liền, thụt lề đều. Dòng trống, chú thích, thụt sâu hơn đều làm đổi nội dung.
        chac = len({len(d) - len(d.lstrip(" ")) for d in khoi}) == 1 and all(
            d[:1] == " " and d == d.rstrip() and d.lstrip()[0] != "#" for d in khoi)
    else:
        while khoi and (not khoi[-1].strip() or khoi[-1][0] == "#"):
            khoi = khoi[:-1]
        chac = all(d[:1].isspace() and d.strip() for d in khoi)
    chu, loi = gia_tri(dong, thay[khoa])
    if not chac or loi or not chu or tho.lower() in ("null", "~"):
        raise KhongDocDuoc(khoa)
    return chu


def doc_danh_sach(dong, thay, khoa):
    """Đọc allowed-tools, trường duy nhất ở đây được viết thành danh sách. Trả danh sách chuỗi."""
    if khoa not in thay:
        return []
    tho, khoi = tach_truong(dong, thay, khoa)
    thut = {re.match(r"\s*", d)[0] for d in khoi if d.strip()}
    khoi = [d.strip() for d in khoi if d.strip()]
    if not tho and not khoi:
        return []
    if not tho and len(thut) == 1 and all(d.startswith("- ") for d in khoi):
        muc = [d[2:] for d in khoi]
    elif tho.startswith("["):
        ca_doan = " ".join([tho, *khoi])
        try:
            if all(isinstance(x, str) for x in json.loads(ca_doan)):
                return json.loads(ca_doan)  # mọi chuỗi đều trong nháy kép
        except ValueError:
            pass
        if not re.fullmatch(r"""\[[^\[\]{}"'#]*\]""", ca_doan):
            raise KhongDocDuoc(khoa)
        muc = [x for x in ca_doan[1:-1].split(",") if x.strip()]
    else:
        return [doc_chuoi(dong, thay, khoa)]
    doc = [gia_tri([f"x: {x}"], 0) for x in muc]
    if any(loi for _, loi in doc):
        raise KhongDocDuoc(khoa)
    return [x for x, _ in doc]


def doc_bat_tat(dong, thay, khoa, mac_dinh):
    if khoa not in thay:
        return mac_dinh
    chu = doc_chuoi(dong, thay, khoa).lower()
    if chu not in BAT_TAT:
        raise KhongDocDuoc(khoa)
    return BAT_TAT[chu]


def kiem_khai_bao(loai, chu):
    """Khai báo bị Claude Code bỏ qua im lặng. Sinh (có phải lỗi không, mã, chữ)."""
    dong, thay, loi = doc_frontmatter(chu)
    if not chu.lstrip("\ufeff").startswith("---"):
        return  # không có frontmatter thì không khai báo gì
    if loi:
        yield False, "khong-doc-duoc", "; ".join(loi)
        return
    for khoa in sorted(thay.keys() - TRUONG[loai]):
        gan = difflib.get_close_matches(khoa, sorted(TRUONG[loai]), 1, 0.75)
        yield False, "truong-la", f"{khoa} không phải trường của {loai}, sẽ bị bỏ qua" + (f"; gần giống {gan[0]}" if gan else "")
    if loai not in ("skill", "commands"):
        return
    co = {}
    for khoa, mac_dinh in (("disable-model-invocation", False), ("user-invocable", True)):
        try:
            co[khoa] = doc_bat_tat(dong, thay, khoa, mac_dinh)
        except KhongDocDuoc as l:
            yield False, "khong-doc-duoc", str(l)
    if co == {"disable-model-invocation": True, "user-invocable": False}:
        yield True, "kich-hoat-chet", "disable-model-invocation bật và user-invocable tắt: không ai gọi được"
    try:
        muc = doc_danh_sach(dong, thay, "allowed-tools")
        if any(MOT_CONG_CU.sub("", x).strip(" ,") for x in muc):
            raise KhongDocDuoc("allowed-tools")
        if rong := sorted(MO_TOANG.intersection(c for x in muc for c in MOT_CONG_CU.findall(x))):
            yield False, "mo-toang", "allowed-tools có " + ", ".join(rong)
    except KhongDocDuoc as l:
        yield False, "khong-doc-duoc", str(l)


def kiem_khai_bao_ca_goc(tep, cac_skill):
    """Skill, và tệp .md trong commands, agents, rules nằm ngay dưới gốc."""
    can = [(f"{d}/SKILL.md", "skill") for d in cac_skill]
    can += [(t, t.split("/")[0]) for t in sorted(tep) if t.split("/")[0] in ("commands", "agents", "rules") and t.endswith(".md")
            and not any(t.startswith(d + "/") for d in cac_skill)]
    for ten, loai in can:
        try:
            khai_bao = list(kiem_khai_bao(loai, tep[ten].decode("utf-8")))
        except UnicodeDecodeError:  # với skill, kiem_noi_dung đã báo LỖI utf-8
            khai_bao = [] if loai == "skill" else [(False, "khong-doc-duoc", "không phải UTF-8")]
        for la_loi, ma, chu in khai_bao:
            yield la_loi, ma, f"{ten}: {chu}"


def do_mo_ta(cac_skill):
    """Trả ({skill tự kích hoạt: số ký tự description và when_to_use}, [skill không đọc được])."""
    do, hong = {}, []
    for ten, tep_skill in cac_skill.items():
        try:
            dong, thay, loi = doc_frontmatter(tep_skill["SKILL.md"].decode("utf-8"))
            if loi or "description" not in thay:
                raise KhongDocDuoc("; ".join(loi) or "thiếu description")
            if not doc_bat_tat(dong, thay, "disable-model-invocation", False):
                do[ten] = sum(len(doc_chuoi(dong, thay, khoa)) for khoa in ("description", "when_to_use") if khoa in thay)
        except KhongDocDuoc as l:
            hong.append(f"{ten}: {l}")
        except UnicodeDecodeError:
            hong.append(f"{ten}: không phải UTF-8")
    return do, hong


def in_mo_ta(cac_skill, loi):
    do, hong = do_mo_ta(cac_skill)
    hong += [f"{chu}: liên kết, không đi theo" for ma, chu in loi if ma == "lien-ket-tuong-trung"]
    an = {ten: do.pop(ten) for ten in list(do) if ten.startswith(".") or "/." in ten}
    print(f"{sum(do.values())} ký tự mô tả của {len(do)} skill tự kích hoạt; {len(cac_skill)} skill trong gốc.")
    if an:
        print(f"Không cộng thư mục ẩn: {sum(an.values())} ký tự của {len(an)} skill.")
    for ten, so in sorted(do.items(), key=lambda x: (-x[1], x[0]))[:5]:
        print(f"{so:6} {sach(ten)}")
    for x in hong:
        print(f"KHÔNG ĐỌC ĐƯỢC, chưa tính: {sach(x)}")
    return 2 if hong else 0


def kiem_lien_ket(ten_tep, chu, tep_skill):
    chu = re.sub(r"^(`{3,}|~{3,}).*?^\1", "", chu, flags=re.S | re.M)
    chu = re.sub(r"`[^`\n]*`", "", chu)
    dich = re.findall(r"\]\(\s*(<[^>\n]*>|[^\s()]+)", chu) + re.findall(r"^ {0,3}\[[^\]\n]+\]:\s*(\S+)", chu, re.M)
    for d in dich:
        d = d.strip("<>")
        if d.startswith("#") or re.match(r"(?:https?://|mailto:)", d, re.I):
            continue
        if re.match(r"[a-z][a-z0-9+.-]+:", d, re.I):
            yield "lien-ket", f"{ten_tep}: chỉ nhận http, https, mailto: {d}"
            continue
        d = unquote(d.split("#")[0].split("?")[0]).replace("\\", "/")
        that = posixpath.normpath(posixpath.join(posixpath.dirname(ten_tep), d))
        if d.startswith("/") or re.match(r"[A-Za-z]:", d) or that.split("/")[0] == "..":
            yield "lien-ket", f"{ten_tep}: trỏ ra ngoài skill: {d}"
        elif that != "." and that not in tep_skill and not any(t.startswith(that + "/") for t in tep_skill):
            yield "lien-ket", f"{ten_tep}: không có {d} (phân biệt hoa thường)"


def kiem_noi_dung(ten_skill, tep_skill):
    for ten, tho in sorted(tep_skill.items()):
        if tim_ky_tu_an(ten):
            yield "ky-tu-an", f"tên tệp {ten}"
        if posixpath.basename(ten) == "SKILL.md" and ten != "SKILL.md":
            yield "long-nhau", f"{ten}: skill nằm trong skill khác"
        try:
            chu = tho.decode("utf-8")
        except UnicodeDecodeError:
            chu = None
        if chu is None or (b"\0" in tho and posixpath.splitext(ten)[1].lower() not in DUOI_CHU):
            if posixpath.splitext(ten)[1].lower() in DUOI_CHU:
                yield "utf-8", f"{ten}: tệp chữ không phải UTF-8"
            continue
        chu_tran = chu.removeprefix("\ufeff")
        for c, cho in tim_ky_tu_an(chu_tran).items():
            yield "ky-tu-an", f"{ten}: U+{ord(c):04X} ở dòng {chu_tran.count(chr(10), 0, cho) + 1}"
        if ten == "SKILL.md":
            yield from kiem_frontmatter(ten_skill, chu)
        if ten.lower().endswith(".md"):
            yield from kiem_lien_ket(ten, chu, tep_skill)


def ghi_chuan(skill):
    return json.dumps({"luoc_do": LUOC_DO, "skill": skill}, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def hang_dung(hang):
    """Danh sách tệp phải đúng [đường dẫn, số byte, SHA-256], có SKILL.md, xếp tăng dần và không trùng."""
    return (isinstance(hang, list) and bool(hang)
            and all(isinstance(h, list) and [type(x) for x in h] == [str, int, str] and h[1] >= 0
                    and re.fullmatch(r"[0-9a-f]{64}", h[2]) for h in hang)
            and all(a[0] < b[0] for a, b in zip(hang, hang[1:]))
            and any(h[0] == "SKILL.md" for h in hang))


def doc_ban_ke(tep):
    """Chỉ nhận đúng dạng mà "lap" ghi ra; bản sửa tay hoặc có khóa trùng đều bị từ chối."""
    try:
        chu = tep.read_bytes().decode("utf-8")
        d = json.loads(chu)
        skill = d["skill"]
        for ten, k in skill.items():
            if not hang_dung(k["tep"]):
                raise ValueError(f"mục {sach(ten)} có danh sách tệp sai dạng, trùng hoặc sai thứ tự")
            if k.keys() != {"ma", "tep", "phieu"} or not k["phieu"].strip() or k["ma"] != ma_chung(k["tep"]):
                raise ValueError(f"mục {sach(ten)} có mã không khớp danh sách tệp hoặc thiếu phiếu")
        if chu != ghi_chuan(skill):
            raise ValueError("không đúng dạng chuẩn, có thể đã sửa tay hoặc bị đổi kiểu xuống dòng")
        return skill
    except OSError as loi:
        raise LoiDauVao(f"Không đọc được bản kê {sach(tep)}") from loi
    except (ValueError, KeyError, TypeError, AttributeError) as loi:
        raise LoiDauVao(f"Bản kê hỏng: {loi}") from loi


def so_ban_ke(cu, moi):
    for ten in sorted(cu.keys() | moi.keys()):
        if ten not in cu:
            yield ten, "skill chưa có trong bản kê"
        elif ten not in moi:
            yield ten, "skill có trong bản kê nhưng không còn trên đĩa"
        elif cu[ten]["ma"] != moi[ten]["ma"]:
            a, b = ({t: (n, h) for t, n, h in x[ten]["tep"]} for x in (cu, moi))
            doi = ([f"thêm {t}" for t in b.keys() - a.keys()] + [f"mất {t}" for t in a.keys() - b.keys()]
                   + [f"sửa {t}" for t in a.keys() & b.keys() if a[t] != b[t]])
            yield ten, "; ".join(sorted(doi))


def main(doi_so=None):
    for luong in (sys.stdout, sys.stderr):
        luong.reconfigure(encoding="utf-8", errors="backslashreplace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("lenh", choices=["kiem", "lap", "do-mo-ta"])
    p.add_argument("goc", type=Path)
    p.add_argument("--ban-ke", type=Path, help="bắt buộc với kiem và lap")
    p.add_argument("--phieu", default="", help="mã phiếu duyệt, bắt buộc với lap")
    p.add_argument("--skill", action="append", default=[], help="skill được phiếu cho đổi, lặp lại được")
    a = p.parse_args(doi_so)
    if a.lenh != "do-mo-ta" and a.ban_ke is None:
        p.error(f"{a.lenh} cần --ban-ke")
    if a.lenh == "lap" and not a.phieu.strip():
        p.error("lap cần --phieu")
    try:
        tep, loi, dem = duyet(a.goc)
        cac_skill = gom_skill(tep)
        if a.lenh == "do-mo-ta":
            return in_mo_ta(cac_skill, loi)
        if any(a.ban_ke.resolve().is_relative_to((a.goc / s).resolve()) for s in cac_skill):
            raise LoiDauVao("Đặt bản kê ngoài thư mục skill.")
        loi += [("ten-tep", f"{t}: tên phải là SKILL.md viết hoa") for t in tep
                if posixpath.basename(t).lower() == "skill.md" and posixpath.basename(t) != "SKILL.md"]
        for ten, tep_skill in cac_skill.items():
            loi += [(ma, f"{ten}: {chu}") for ma, chu in kiem_noi_dung(ten, tep_skill)]
        khai_bao = list(kiem_khai_bao_ca_goc(tep, cac_skill))
        loi += [(ma, chu) for la_loi, ma, chu in khai_bao if la_loi]
        nhac = [(ma, chu) for la_loi, ma, chu in khai_bao if not la_loi]
        moi = {ten: mo_ta(t) for ten, t in cac_skill.items()}
        lan_dau = a.lenh == "lap" and not a.ban_ke.exists()
        cu = {} if lan_dau else doc_ban_ke(a.ban_ke)
        lech = list(so_ban_ke(cu, moi))
        if a.lenh == "kiem":
            loi += [("ban-ke", f"{ten}: {chu}") for ten, chu in lech]
        elif not lan_dau:
            loi += [("ngoai-phieu", f"{ten}: {chu}") for ten, chu in lech if ten not in a.skill]
            loi += [("ngoai-phieu", f"{ten}: được nêu nhưng không đổi") for ten in a.skill if ten not in dict(lech)]
        for ma, chu in loi:
            print(f"LỖI [{ma}] {sach(chu)}")
        for ma, chu in nhac:
            print(f"NHẮC [{ma}] {sach(chu)}")
        for t in dem:
            print(f"[lưu ý] KHÔNG BĂM {sach(t)}: bộ đệm Python, nên xóa")
        if a.lenh == "lap" and not loi:
            doi = dict(lech)
            ra = {t: k | {"phieu": a.phieu.strip() if t in doi else cu[t]["phieu"]} for t, k in moi.items()}
            tam = a.ban_ke.with_name(a.ban_ke.name + ".tam")
            tam.write_bytes(ghi_chuan(ra).encode("utf-8"))
            tam.replace(a.ban_ke)
            for t in doi:
                print(f"Đã ghi {sach(t)} | {moi[t]['ma'] if t in moi else 'đã gỡ'}")
    except (LoiDauVao, OSError) as l:
        print(f"LỖI: {l}", file=sys.stderr)
        return 2
    print(f"{len(moi)} skill, {len(loi)} lỗi, {len(nhac)} nhắc.")
    return int(bool(loi))


if __name__ == "__main__":
    sys.exit(main())

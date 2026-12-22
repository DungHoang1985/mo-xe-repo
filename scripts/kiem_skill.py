"""Kiểm toàn vẹn thư mục skill: không gọi mạng, không chạy skill, chỉ dùng thư viện chuẩn.

    python -I scripts/kiem_skill.py kiem <gốc-skill> --ban-ke <tệp.json>
    python -I scripts/kiem_skill.py lap  <gốc-skill> --ban-ke <tệp.json> --phieu <mã> [--skill <tên> ...]

"kiem" không ghi gì. "lap" ghi mã mới cho đúng các skill được nêu; skill khác cũng đổi thì từ chối.
Mã thoát: 0 đạt, 1 có lỗi, 2 không kiểm được (sai đường dẫn, không có skill, tệp đổi khi đang đọc).
"""

import argparse
import hashlib
import json
import os
import posixpath
import re
import stat
import sys
from pathlib import Path
from urllib.parse import unquote

LUOC_DO = "mo-xe-repo/skill/v1"
DUOI_CHU = {"", ".md", ".txt", ".py", ".ps1", ".psm1", ".sh", ".bat", ".cmd", ".js", ".mjs", ".ts",
            ".json", ".yaml", ".yml", ".toml", ".ini", ".csv", ".html", ".css", ".xml"}

# Ký tự không hiện ra hoặc đảo chiều đọc. BOM đầu tệp và ký tự nối trong emoji là dùng bình thường.
KY_TU_AN = re.compile(
    "[\u0000-\u0008\u000b\u000e-\u001f\u007f-\u009f"
    "\u00ad\u034f\u061c\u115f\u1160\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069"
    "\u3164\ufeff\uffa0\U000e0000-\U000e007f\U000e0100-\U000e01ef]"
    "|[\ufe00-\ufe0f]{2,}"
)
NOI_EMOJI = re.compile("(?<=[\u2600-\u27bf\ufe0f\U0001f000-\U0001faff])\u200d(?=[\u2600-\u27bf\U0001f000-\U0001faff])")


class LoiDauVao(Exception):
    pass


def sach(chu):
    return "".join(c if c.isprintable() else f"\\u{ord(c):04x}" for c in str(chu))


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
    """Trả ({đường dẫn posix: bytes}, [liên kết], [__pycache__]). Không đi theo liên kết bên trong gốc."""
    tep, lien_ket, dem = {}, [], []

    def di(thu_muc, tien_to):
        with os.scandir(thu_muc) as cac_muc:
            for muc in cac_muc:
                ten = tien_to + muc.name
                tt = os.lstat(muc.path)
                if la_lien_ket(tt):
                    lien_ket.append(ten)
                elif stat.S_ISDIR(tt.st_mode):
                    if muc.name == "__pycache__":
                        dem.append(ten)
                    elif muc.name != ".git":
                        di(muc.path, ten + "/")
                else:
                    tep[ten] = doc_tep(muc.path)

    try:
        di(goc, "")
    except OSError as loi:
        raise LoiDauVao(f"Không đọc được {sach(loi.filename or goc)}") from loi
    return tep, lien_ket, dem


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


def kiem_frontmatter(ten_skill, chu):
    dong = chu.lstrip("\ufeff").splitlines()
    if not dong or dong[0].rstrip() != "---":
        yield "frontmatter", "dòng đầu không phải ---"
        return
    het = next((i for i, d in enumerate(dong[1:], 1) if d.rstrip() == "---"), None)
    if het is None:
        yield "frontmatter", "thiếu dòng --- đóng"
        return
    dong, thay = dong[1:het], {}
    for i, d in enumerate(dong):
        if not d.strip() or d[0].isspace() or d[0] == "#" or d.startswith("- "):
            continue
        m = re.match(r"([A-Za-z_][\w-]*):(?:\s|$)", d)
        if not m:
            yield "frontmatter", f"dòng {i + 2} không có dạng khóa: giá trị"
        elif m[1] in thay:
            yield "frontmatter", f"khóa {m[1]} lặp lại"
        else:
            thay[m[1]] = i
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


def kiem_lien_ket(ten_tep, chu, tep_skill):
    chu = re.sub(r"^(`{3,}|~{3,}).*?^\1", "", chu, flags=re.S | re.M)
    chu = re.sub(r"`[^`\n]*`", "", chu)
    dich = re.findall(r"\]\(\s*(<[^>\n]*>|[^\s()]+)", chu) + re.findall(r"^ {0,3}\[[^\]\n]+\]:\s*(\S+)", chu, re.M)
    for d in dich:
        d = d.strip("<>")
        if d.startswith("#") or re.match(r"(?:[a-z][a-z0-9+.-]+:|//)", d, re.I):
            continue
        d = unquote(d.split("#")[0].split("?")[0]).replace("\\", "/")
        that = posixpath.normpath(posixpath.join(posixpath.dirname(ten_tep), d))
        if d.startswith("/") or re.match(r"[A-Za-z]:", d) or that.split("/")[0] == "..":
            yield "lien-ket", f"{ten_tep}: trỏ ra ngoài skill: {d}"
        elif that != "." and that not in tep_skill and not any(t.startswith(that + "/") for t in tep_skill):
            yield "lien-ket", f"{ten_tep}: không có {d} (phân biệt hoa thường)"


def kiem_noi_dung(ten_skill, tep_skill):
    for ten, tho in sorted(tep_skill.items()):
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
        ma = {}
        for m in KY_TU_AN.finditer(NOI_EMOJI.sub(" ", chu[1:] if chu[:1] == "\ufeff" else chu)):
            ma.setdefault(f"U+{ord(m[0][0]):04X}", m.start())
        for k in sorted(ma):
            yield "ky-tu-an", f"{ten}: {k} ở dòng {chu.count(chr(10), 0, ma[k] + 1) + 1}"
        if ten == "SKILL.md":
            yield from kiem_frontmatter(ten_skill, chu)
        if ten.lower().endswith(".md"):
            yield from kiem_lien_ket(ten, chu, tep_skill)


def ghi_chuan(skill):
    return json.dumps({"luoc_do": LUOC_DO, "skill": skill}, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def doc_ban_ke(tep):
    """Chỉ nhận đúng dạng mà "lap" ghi ra; bản sửa tay hoặc có khóa trùng đều bị từ chối."""
    try:
        chu = tep.read_bytes().decode("utf-8")
        d = json.loads(chu)
        skill = d["skill"]
        for ten, k in skill.items():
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
    p.add_argument("lenh", choices=["kiem", "lap"])
    p.add_argument("goc", type=Path)
    p.add_argument("--ban-ke", type=Path, required=True)
    p.add_argument("--phieu", default="", help="mã phiếu duyệt, bắt buộc với lap")
    p.add_argument("--skill", action="append", default=[], help="skill được phiếu cho đổi, lặp lại được")
    a = p.parse_args(doi_so)
    if a.lenh == "lap" and not a.phieu.strip():
        p.error("lap cần --phieu")
    try:
        tep, lien_ket, dem = duyet(a.goc)
        cac_skill = gom_skill(tep)
        if any(a.ban_ke.resolve().is_relative_to((a.goc / s).resolve()) for s in cac_skill):
            raise LoiDauVao("Đặt bản kê ngoài thư mục skill.")
        loi = [("lien-ket-tuong-trung", t) for t in lien_ket]
        loi += [("ten-tep", f"{t}: tên phải là SKILL.md viết hoa") for t in tep
                if posixpath.basename(t).lower() == "skill.md" and posixpath.basename(t) != "SKILL.md"]
        for ten, tep_skill in cac_skill.items():
            loi += [(ma, f"{ten}: {chu}") for ma, chu in kiem_noi_dung(ten, tep_skill)]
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
    print(f"{len(moi)} skill, {len(loi)} lỗi.")
    return int(bool(loi))


if __name__ == "__main__":
    sys.exit(main())

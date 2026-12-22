"""Lưới lọc PR trước khi xếp hàng người soát: chỉ bắt lỗi rõ ràng, không thay người soát.

    python -I scripts/kiem_pr.py [kho] --sha-bao-cao <sha> --pr <số> [--goc origin/main] [--dau HEAD]

CHẶN là chắc chắn sai, NHẮC là đáng xem. Chỉ đọc git; --pr cần lệnh gh.
Mã thoát: 0 không có gì bị chặn, 1 có mục CHẶN, 2 có phần không kiểm được.
"""

import argparse
import ast
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I không tự thêm thư mục này
from quet_rieng_tu import RULES

CHAN, NHAC, KHONG_KIEM = "CHẶN", "NHẮC", "KHÔNG KIỂM ĐƯỢC"
SINH_RA = re.compile(r"(?:^|/)(?:__pycache__|node_modules)/|\.py[co]$|(?:^|/)(?:\.DS_Store|Thumbs\.db)$")
BO_QUA = re.compile(r"pytest\.(?:mark\.)?(?:skip|skipif|xfail|importorskip)|unittest\.(?:skip|skipIf|skipUnless|expectedFailure)|self\.skipTest")
DUOI_TS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
TEST_TS = re.compile(r"\s*(?:it|test)(?:\.\w+)*\(")
BO_QUA_TS = re.compile(r"\s*(?:it|test|describe)\.(?:skip|only|todo)\b|\s*(?:xit|xdescribe|fit|fdescribe)\(")


class KhongKiemDuoc(Exception):
    pass


def goi(kho, *lenh):
    try:
        return subprocess.run(lenh, cwd=kho, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as loi:
        ly_do = getattr(loi, "stderr", b"") or str(loi).encode()
        raise KhongKiemDuoc(f"{' '.join(lenh[:3])}: {ly_do.decode('utf-8', 'replace').strip()[:200]}") from loi


def git(kho, *lenh):
    return goi(kho, "git", *lenh).decode("utf-8", "surrogateescape")


def doc_thay_doi(kho, goc, dau):
    """Trả {đường dẫn: (bytes trước, bytes sau)}; None là không có tệp ở phía đó. Đổi tên tính là xóa rồi thêm."""
    phan = git(kho, "diff", "--raw", "--no-abbrev", "--no-renames", "-z", goc, dau).split("\0")
    doi = {}
    for tin, ten in zip(phan[::2], phan[1::2]):
        mode_cu, mode_moi, cu, moi, _ = tin.lstrip(":").split()
        doi[ten] = tuple(None if mode in ("000000", "160000") else goi(kho, "git", "cat-file", "blob", ma)
                         for mode, ma in ((mode_cu, cu), (mode_moi, moi)))
    return doi


def chu(tho):
    return (tho or b"").decode("utf-8", "replace")


def kiem_sha(dau, sha_bao_cao):
    """SHA trong báo cáo phải là đầu nhánh."""
    if not sha_bao_cao:
        yield KHONG_KIEM, "chưa đưa --sha-bao-cao"
    elif not re.fullmatch(r"[0-9a-f]{7,40}", sha_bao_cao.lower()) or not dau.startswith(sha_bao_cao.lower()):
        yield CHAN, f"báo cáo ghi {sha_bao_cao}, đầu nhánh là {dau}"


def kiem_ci(kho, dau, pr):
    """CI ở đúng đầu nhánh phải có lượt thành công và không còn lượt nào đỏ hay đang chờ; kho riêng tư chỉ nhắc."""
    if not pr:
        yield KHONG_KIEM, "chưa đưa --pr nên không biết CI"
        return
    try:
        tt = json.loads(goi(kho, "gh", "pr", "view", str(pr), "--json", "headRefOid,statusCheckRollup"))
        rieng = json.loads(goi(kho, "gh", "repo", "view", "--json", "isPrivate"))["isPrivate"]
    except (KhongKiemDuoc, ValueError, KeyError) as loi:
        yield KHONG_KIEM, f"không đọc được CI: {loi}"
        return
    if tt["headRefOid"] != dau:
        yield CHAN, f"đầu PR trên GitHub là {tt['headRefOid']}, khác bản đang kiểm {dau}"
        return
    # (việc, giờ bắt đầu, kết quả). Lượt chưa bắt đầu có giờ trống hoặc năm 0001.
    luot = [((v.get("workflowName"), v.get("name") or v.get("context")), (v.get("startedAt") or "0001").removeprefix("0001"),
             v.get("conclusion") or v.get("state") or "") for v in tt["statusCheckRollup"] or []]
    dat = ("SUCCESS", "NEUTRAL", "SKIPPED")
    do = [(viec, gio, kq) for viec, gio, kq in luot if kq not in dat]
    # Chỉ coi là lượt cũ khi đã xong và biết chắc có lượt cùng việc bắt đầu sau nó.
    cu = [(viec, gio, kq) for viec, gio, kq in do if gio[:1].isdigit() and kq not in ("", "PENDING", "EXPECTED")
          and any(v == viec and g > gio for v, g, _ in luot)]
    chua_xanh = sorted({str(x[0][1]) for x in do if x not in cu})
    if chua_xanh or not any(kq == "SUCCESS" for _, _, kq in luot):
        yield NHAC if rieng else CHAN, "CI chưa xanh: " + (", ".join(chua_xanh) or "không có lượt nào thành công")
    elif cu:
        yield NHAC, "CI có lượt cũ không xanh, đã có lượt sau: " + ", ".join(sorted({str(x[0][1]) for x in cu}))


def doc_test_python(tho):
    """Trả (số lần xuất hiện của mỗi tên hàm test, số lần nhắc tới mỗi cách bỏ qua test)."""
    ten, bo = Counter(), Counter()
    for nut in ast.walk(ast.parse(tho or b"")):
        if isinstance(nut, (ast.FunctionDef, ast.AsyncFunctionDef)) and nut.name.startswith("test"):
            ten[nut.name] += 1
        elif isinstance(nut, ast.Attribute) and BO_QUA.fullmatch(goi_ten := ast.unparse(nut)):
            bo[goi_ten] += 1
    return ten, bo


def kiem_test(doi):
    """Số hàm test không được giảm; thêm chỗ bỏ qua test thì nhắc."""
    truoc, sau = ([Counter(), Counter()] for _ in range(2))
    for ten_tep, hai_ban in doi.items():
        if ten_tep.endswith(".py"):
            try:
                doc = [doc_test_python(b) for b in hai_ban]
            except (SyntaxError, ValueError, RecursionError):
                yield "2", KHONG_KIEM, f"{ten_tep}: không đọc được cú pháp Python"
                continue
            for tong, them in zip((truoc, sau), doc):
                for a, b in zip(tong, them):
                    a.update(b)
    mat = truoc[0] - sau[0]
    if mat:
        cu, moi = truoc[0].total(), sau[0].total()
        yield "2", CHAN if moi < cu else NHAC, f"test Python {cu} → {moi}, mất: {', '.join(sorted(mat))}"
    if them := sau[1] - truoc[1]:
        yield "3", NHAC, "thêm " + ", ".join(f"{t} ×{n}" for t, n in sorted(them.items()))
    # TypeScript chỉ đếm theo dòng nên không chắc chắn, chỉ nhắc.
    ts = [[d for ten, hai_ban in doi.items() if ten.endswith(DUOI_TS) for d in chu(hai_ban[i]).splitlines()] for i in (0, 1)]
    cu, moi = (sum(bool(TEST_TS.match(d)) for d in dong) for dong in ts)
    if moi < cu:
        yield "2", NHAC, f"dòng mở test TS/JS {cu} → {moi}"
    cu, moi = (sum(bool(BO_QUA_TS.match(d)) for d in dong) for dong in ts)
    if moi > cu:
        yield "3", NHAC, f"dòng skip/only/todo TS/JS {cu} → {moi}"


def kiem_an(kho):
    """Không tệp nào được đánh dấu để git status không thấy thay đổi."""
    try:
        muc = [m for m in git(kho, "ls-files", "-v", "-z").split("\0") if m]
    except KhongKiemDuoc as loi:
        yield KHONG_KIEM, str(loi)
        return
    if not muc:
        yield KHONG_KIEM, "chỉ mục git trống, hãy chạy trong worktree của tác giả"
    if ds := [m[2:] for m in muc if m[0].islower()]:
        yield CHAN, "assume-unchanged: " + ", ".join(ds[:10])
    if ds := [m[2:] for m in muc if m[0] in "Ss"]:
        thua = subprocess.run(["git", "config", "--bool", "core.sparseCheckout"], cwd=kho, capture_output=True).stdout.strip() == b"true"
        yield NHAC if thua else CHAN, f"skip-worktree ({len(ds)} tệp): " + ", ".join(ds[:10])


def kiem_cau_hinh(doi):
    """Đổi .gitignore hoặc workflow thì người soát phải xem."""
    if ds := [t for t in doi if PurePosixPath(t).name == ".gitignore" or t.startswith((".github/workflows/", ".github/actions/"))]:
        yield NHAC, "đổi " + ", ".join(ds)


def kiem_tep_la(kho, goc, dau, doi):
    """Tệp sinh ra không được vào PR; nhị phân, đường dẫn máy và email mới thì nhắc."""
    if ds := [t for t, (_, sau) in doi.items() if sau is not None and SINH_RA.search(t)]:
        yield CHAN, "tệp sinh ra: " + ", ".join(ds[:10])
    lich_su = set(git(kho, "log", "--format=", "--name-only", "--no-renames", "--diff-filter=A", "-z", f"{goc}..{dau}").split("\0"))
    if ds := sorted(t for t in lich_su if SINH_RA.search(t) and t not in ds):
        yield NHAC, "tệp sinh ra còn trong lịch sử nhánh, nên gộp squash: " + ", ".join(ds[:10])
    for ten, (truoc, sau) in doi.items():
        if sau is None or SINH_RA.search(ten):
            continue
        if b"\0" in sau:
            yield NHAC, f"nhị phân: {ten}"
            continue
        cu = set(chu(truoc).splitlines())
        for nhan, tieng in (("email", "email"), ("windows", "đường dẫn máy")):
            if so := [i for i, d in enumerate(chu(sau).splitlines(), 1) if d not in cu and RULES[nhan].search(d)]:
                yield NHAC, f"{tieng}: {ten}, dòng {', '.join(map(str, so[:5]))}" + (f" và {len(so) - 5} dòng khác" if len(so) > 5 else "")


def kiem(kho, goc, dau, sha_bao_cao, pr):
    """Sinh (số phép, mức, chữ). Luôn chạy từ gốc kho, vì git ở thư mục con chỉ thấy một phần."""
    try:
        kho = git(kho, "rev-parse", "--show-toplevel").rstrip("\r\n")
    except KhongKiemDuoc:
        pass  # kho bare không có worktree; phép 4 sẽ báo không kiểm được
    dau = git(kho, "rev-parse", "--verify", f"{dau}^{{commit}}").strip()
    goc = git(kho, "merge-base", goc, dau).strip()
    doi = doc_thay_doi(kho, goc, dau)
    if not doi:
        raise KhongKiemDuoc("không có thay đổi nào giữa gốc và đầu nhánh")
    yield from (("1", *x) for x in kiem_sha(dau, sha_bao_cao))
    yield from (("1", *x) for x in kiem_ci(kho, dau, pr))
    yield from kiem_test(doi)
    yield from (("4", *x) for x in kiem_an(kho))
    yield from (("5", *x) for x in kiem_cau_hinh(doi))
    yield from (("6", *x) for x in kiem_tep_la(kho, goc, dau, doi))


def main(doi_so=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kho", nargs="?", default=".", type=Path)
    p.add_argument("--goc", default="origin/main")
    p.add_argument("--dau", default="HEAD")
    p.add_argument("--sha-bao-cao", default="")
    p.add_argument("--pr", type=int)
    a = p.parse_args(doi_so)
    try:
        muc = list(kiem(a.kho, a.goc, a.dau, a.sha_bao_cao, a.pr))
    except KhongKiemDuoc as loi:
        muc = [("0", KHONG_KIEM, str(loi))]
    muc.sort(key=lambda m: ((CHAN, KHONG_KIEM, NHAC).index(m[1]), m[0]))
    for so, loai, noi_dung in muc:
        print(f"[{loai}] phép {so}: " + "".join(c if c.isprintable() else "?" for c in noi_dung))
    dem = Counter(m[1] for m in muc)
    print(f"{dem[CHAN]} chặn, {dem[KHONG_KIEM]} không kiểm được, {dem[NHAC]} nhắc. Người soát vẫn phải soát đủ.")
    return 1 if dem[CHAN] else 2 if dem[KHONG_KIEM] else 0


if __name__ == "__main__":
    for luong in (sys.stdout, sys.stderr):
        luong.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())

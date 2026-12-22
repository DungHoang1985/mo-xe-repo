"""Phép thử kiểm toàn vẹn skill. Chạy: python -I scripts/thu_kiem_skill.py"""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LENH = Path(__file__).resolve().with_name("kiem_skill.py")
DAU = "---\nname: mau\ndescription: Làm việc mẫu.\n---\n"


class KiemSkill(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.goc = Path(tam.name) / "skill"
        self.ban_ke = Path(tam.name) / "ban-ke.json"
        self.ghi("mau/SKILL.md", DAU + "# Mẫu\n\nXem [phụ lục](phu/a.md), chạy `scripts/chay.py`.\n")
        self.ghi("mau/phu/a.md", "# A\n\n[về](../SKILL.md#mau) [ngoài](https://example.com) 👩\u200d💻 ❤️\n")
        self.ghi("mau/scripts/chay.py", "print(1)\n")

    def ghi(self, ten, noi_dung):
        p = self.goc / ten
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(noi_dung if isinstance(noi_dung, bytes) else noi_dung.encode("utf-8"))

    def chay(self, lenh, *them):
        kq = subprocess.run([sys.executable, "-I", str(LENH), lenh, str(self.goc), "--ban-ke", str(self.ban_ke), *them],
                            capture_output=True, encoding="utf-8")
        return kq.returncode, kq.stdout + kq.stderr

    def dat(self, lenh, *them):
        ma, ra = self.chay(lenh, *them)
        self.assertEqual(ma, 0, ra)
        return ra

    def truot(self, lenh, *them, dau_hieu, ma_thoat=1):
        ma, ra = self.chay(lenh, *them)
        self.assertEqual(ma, ma_thoat, ra)
        self.assertIn(dau_hieu, ra)

    def noi(self, cho):
        """Junction trên Windows, symlink ở nơi khác, trỏ ra ngoài gốc skill."""
        ngoai = self.goc.parent / "ngoai"
        ngoai.mkdir(exist_ok=True)
        dich = self.goc / cho
        dich.parent.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(dich), str(ngoai)], check=True, capture_output=True)
        else:
            dich.symlink_to(ngoai)

    def lap(self):
        self.dat("lap", "--phieu", "P-1")
        self.dat("kiem")

    def test_sua_script_ma_skill_md_giu_nguyen(self):
        self.lap()
        self.ghi("mau/scripts/chay.py", "print(2)\n")
        self.truot("kiem", dau_hieu="[ban-ke] mau: sửa scripts/chay.py")

    def test_them_bot_tep_va_skill(self):
        self.lap()
        self.ghi("mau/la.txt", "x")
        self.truot("kiem", dau_hieu="thêm la.txt")
        (self.goc / "mau/la.txt").unlink()
        (self.goc / "mau/scripts/chay.py").unlink()
        self.truot("kiem", dau_hieu="mất scripts/chay.py")
        self.ghi("mau/scripts/chay.py", "print(1)\n")
        self.dat("kiem")
        self.ghi("hai/SKILL.md", DAU.replace("mau", "hai"))
        self.truot("kiem", dau_hieu="chưa có trong bản kê")
        (self.goc / "mau/SKILL.md").unlink()
        self.truot("kiem", dau_hieu="không còn trên đĩa")

    def test_lap_chi_nhan_skill_trong_phieu(self):
        self.ghi("hai/SKILL.md", DAU.replace("mau", "hai"))
        self.lap()
        self.ghi("hai/moi.txt", "x")
        self.ghi("mau/lén.txt", "x")
        self.truot("lap", "--phieu", "P-2", "--skill", "hai", dau_hieu="[ngoai-phieu] mau: thêm lén.txt")
        self.truot("kiem", dau_hieu="[ban-ke] hai")
        (self.goc / "mau/lén.txt").unlink()
        self.dat("lap", "--phieu", "P-2", "--skill", "hai")
        skill = json.loads(self.ban_ke.read_text(encoding="utf-8"))["skill"]
        self.assertEqual((skill["hai"]["phieu"], skill["mau"]["phieu"]), ("P-2", "P-1"))
        self.truot("lap", dau_hieu="cần --phieu", ma_thoat=2)
        self.truot("lap", "--phieu", "P-3", "--skill", "mau", dau_hieu="không đổi")

    def test_ban_ke_sua_tay(self):
        self.lap()
        goc = self.ban_ke.read_text(encoding="utf-8")
        for hong in (goc.replace('"P-1"', '""'), goc.replace("\n", " \n", 1), goc.replace("chay.py", "khac.py"), "{}"):
            self.ban_ke.write_bytes(hong.encode("utf-8"))
            self.truot("kiem", dau_hieu="Bản kê hỏng", ma_thoat=2)
        self.ban_ke.unlink()
        self.truot("kiem", dau_hieu="Không đọc được bản kê", ma_thoat=2)

    def test_ky_tu_an(self):
        for ky_tu, ma in (("\u200b", "U+200B"), ("\u202e", "U+202E"), ("\u3164", "U+3164"), ("\U000e0041", "U+E0041"),
                          ("\ufe01\ufe02", "U+FE01"), ("\x1b", "U+001B"), ("a\u200db", "U+200D")):
            self.ghi("mau/scripts/chay.py", f"print(1)\n# x{ky_tu}\n")
            self.truot("lap", "--phieu", "P", dau_hieu=f"[ky-tu-an] mau: scripts/chay.py: {ma} ở dòng 2")
        self.assertFalse(self.ban_ke.exists())

    def test_utf8(self):
        self.ghi("mau/anh.png", b"\x89PNG\0\xff")
        self.ghi("mau/scripts/co-bom.ps1", "\ufeffWrite-Output 1\n")
        self.lap()
        self.ghi("mau/scripts/x.ps1", "ẩn".encode("utf-16"))
        self.truot("kiem", dau_hieu="[utf-8]")

    def test_frontmatter(self):
        for dau, dau_hieu in (
            ("# Không có\n", "dòng đầu không phải ---"),
            ("---\nname: mau\n", "thiếu dòng --- đóng"),
            ("---\nname: mau\n---\n", "thiếu description"),
            ("---\nname: khac\ndescription: x\n---\n", "name phải trùng"),
            ("---\nname: mau\nname: mau\ndescription: x\n---\n", "khóa name lặp lại"),
            ("---\nname: mau\ndescription: Dùng khi: x\n---\n", "dấu hai chấm"),
            ('---\nname: mau\ndescription: "hở\n---\n', "nháy kép không hợp lệ"),
            ("---\nname: mau\ndescription: [x]\n---\n", "nghĩa riêng trong YAML"),
            ("---\nname: mau\ndescription: " + "x" * 1025 + "\n---\n", "trần 1024"),
            ("---\nname: mau\ndescription: x\nhỏng\n---\n", "không có dạng khóa"),
        ):
            with self.subTest(dau_hieu):
                self.ghi("mau/SKILL.md", dau)
                self.truot("lap", "--phieu", "P", dau_hieu=dau_hieu)
        for gt in ("'Dùng khi: x'", '"Dùng khi: x"', ">-\n  Dùng khi: x\n  và y", "nối\n  dòng"):
            with self.subTest(gt):
                self.ban_ke.unlink(missing_ok=True)
                self.ghi("mau/SKILL.md", f"---\nname: mau\ndescription: {gt}\nallowed-tools:\n  - Read\n---\n")
                self.dat("lap", "--phieu", "P")

    def test_lien_ket(self):
        for dich, dau_hieu in (("thieu.md", "không có thieu.md"), ("Phu/a.md", "không có Phu/a.md"),
                               ("../hai/x.md", "trỏ ra ngoài"), ("/etc/x", "trỏ ra ngoài"), ("<co cach.md>", "không có co cach.md")):
            self.ghi("mau/SKILL.md", DAU + f"[x]({dich})\n")
            self.truot("lap", "--phieu", "P", dau_hieu=dau_hieu)
        self.ghi("mau/SKILL.md", DAU + "[x](phu) `[y](thieu.md)`\n```\n[z](thieu.md)\n```\n")
        self.dat("lap", "--phieu", "P")

    def test_duong_dan_claude_skill_dir(self):
        self.ghi("mau/SKILL.md", DAU + "[x](${CLAUDE_SKILL_DIR}/phu/a.md)\n"
                 "Chạy `${CLAUDE_SKILL_DIR}/scripts/chay.py`.\n"
                 "Xem ${CLAUDE_SKILL_DIR}/phu/a.md.\n")
        self.ghi("mau/phu/a.md", "[về]: ${CLAUDE_SKILL_DIR}/SKILL.md#mau\n")
        self.lap()

    def test_duong_dan_claude_skill_dir_sai(self):
        self.ghi("hai/SKILL.md", DAU.replace("mau", "hai"))
        for mau, loi in (
            ("[x](${CLAUDE_SKILL_DIR}/phu/A.md)", "không có"),
            ("`${CLAUDE_SKILL_DIR}/thieu.md`", "không có"),
            ("${CLAUDE_SKILL_DIR}/thieu.md", "không có"),
            ("[x](${CLAUDE_SKILL_DIR}/../hai/SKILL.md)", "trỏ ra ngoài skill"),
            ("`${CLAUDE_SKILL_DIR}/%2e%2e/mau/SKILL.md`", "trỏ ra ngoài skill"),
            ("[x](${CLAUDE_SKILL_DIR}//SKILL.md)", "trỏ ra ngoài skill"),
        ):
            with self.subTest(mau=mau):
                self.ban_ke.unlink(missing_ok=True)
                self.ghi("mau/SKILL.md", DAU + mau + "\n")
                self.truot("lap", "--phieu", "P", dau_hieu=loi)

    def bien_goc(self, mau, dau_hieu=None):
        """Không có dấu hiệu thì phải đạt. Skill bên cạnh có thật, để đường ra ngoài không trượt chỉ vì thiếu tệp."""
        self.ghi("hai/SKILL.md", DAU.replace("mau", "hai"))
        with self.subTest(mau=mau):
            self.ban_ke.unlink(missing_ok=True)
            self.ghi("mau/SKILL.md", (mau if mau.startswith("---") else DAU + mau).replace("$C", "${CLAUDE_SKILL_DIR}") + "\n")
            if dau_hieu:
                self.truot("lap", "--phieu", "P", dau_hieu=dau_hieu)
            else:
                self.dat("lap", "--phieu", "P")

    def test_bien_goc_ra_ngoai_trong_ma(self):
        for mau in ("Chạy `python $C/../hai/x.py`.", "Chạy `python $C/scripts/../../hai/x.py --a`.", "`Bash(python $C/../hai/x.py:*)`",
                    "```sh\npython $C/../hai/x.py\n```", "~~~\ncat $C\\..\\hai\\SKILL.md\n~~~", "- a\n  ```sh\n  cat $C/../hai/x.py\n  ```",
                    '```sh\ncat "$C"/../hai/SKILL.md\n```', '`cat "$C/co cach/../../hai/x.py"`', "`cat $C/%2e%2e/hai/SKILL.md`",
                    "---\nname: mau\ndescription: x\nallowed-tools: Bash(python $C/../hai/x.py:*)\n---"):
            self.bien_goc(mau, "trỏ ra ngoài skill")

    def test_bien_goc_ra_ngoai_o_cuoi_cau(self):
        for mau in ("$C/..", "Xem $C/...", "Xem $C/.., rồi", "(xem $C/..)", "**$C/..**", "`$C/..`", "Xem $C/phu/../..!", "[$C/..](phu/a.md)"):
            self.bien_goc(mau, "trỏ ra ngoài skill")

    def test_bien_goc_ra_ngoai_sau_dau_thang(self):
        for mau in ("Xem $C/phu#/../../hai/SKILL.md", "`$C/phu?x/../../../hai/SKILL.md`"):
            self.bien_goc(mau, "trỏ ra ngoài skill")

    def test_bien_goc_ra_ngoai_trong_mau(self):
        for mau in ("$C/../*.py", "`$C/*/../../hai/*.md`", "$C/**/../hai/x.md", "$C/{phu,../hai}/a.md", "$C/{phu,..}", "$C/{,a}/../hai/x.md",
                    "$C/<ten>/../../hai", "$C/$TEN/../../hai"):
            self.bien_goc(mau, "trỏ ra ngoài skill")

    def test_bien_goc_dung_khong_bi_chan_oan(self):
        for mau in ("Xem **$C/phu/a.md** và *$C/phu/a.md*.", "**Xem $C/phu/a.md**.", "Theo $C/phu/a.md: làm.", "Đọc $C/phu/a.md!", "Đọc $C/phu/a.md…",
                    "Có $C/phu/a.md?", "a|$C/phu/a.md|b", "Dòng $C/scripts/chay.py:12.", "“$C/phu/a.md”", "<code>$C/phu/a.md</code>",
                    "Chạy $C/scripts/*.py, $C/phu/**, $C/scripts/ch*.", "Ghi $C/ra/{ten}.json, $C/{a,b}.md, $C/ra/<ngày>.md, $C/ra/$TEN.md",
                    "$C/ra-{ngay}/../phu/a.md", '`python "$C"/scripts/chay.py --ra $C/ra/kq.json`', "```sh\npython $C/scripts/chay.py > $C/kq.txt\n```",
                    "[$C/phu/a.md](phu/a.md)", "[x](<$C/phu/a.md>)", "$C/phu/a.md#muc",
                    "---\nname: mau\ndescription: x\nallowed-tools: Bash(python $C/scripts/chay.py:*), Read\n---"):
            self.bien_goc(mau)
        self.ghi("mau/phu/co cach.md", "x")
        self.bien_goc('Xem "$C/phu/co cach.md" và [x](<$C/phu/co cach.md>).')

    def test_bien_goc_thieu_tep_van_bi_chan(self):
        for mau in ("**$C/thieu.md**", "*$C/thieu.md*", "$C/thieu.md:", "$C/thieu.md!", "a|$C/thieu.md|b", "$C/thieu.md#muc", '"$C/thieu.md"',
                    '"$C"/thieu.md', "Đọc `$C/thieu.md`.",
                    "---\nname: mau\ndescription: x\nallowed-tools: Bash(python $C/scripts/thieu.py:*)\n---"):
            self.bien_goc(mau, "không có ${CLAUDE_SKILL_DIR}/")

    def test_long_nhau_va_ten_viet_thuong(self):
        self.ghi("mau/con/SKILL.md", DAU.replace("mau", "con"))
        self.truot("lap", "--phieu", "P", dau_hieu="[long-nhau]")
        (self.goc / "mau/con/SKILL.md").unlink()
        self.ghi("hai/skill.md", DAU.replace("mau", "hai"))
        self.truot("lap", "--phieu", "P", dau_hieu="[ten-tep]")

    def test_lien_ket_tuong_trung(self):
        self.noi("mau/noi")
        self.truot("lap", "--phieu", "P", dau_hieu="[lien-ket-tuong-trung] mau/noi")

    def test_ky_tu_an_moi_loai(self):
        for ky_tu in "\ufe00\ufe0d\u206a\ufff9\u2800\u17b4\u2028\u2029\u180b\u0085\ufe0f\u200d\U000e0041":
            with self.subTest(f"U+{ord(ky_tu):04X}"):
                self.ghi("mau/SKILL.md", DAU + f"a{ky_tu}b\n")
                self.truot("lap", "--phieu", "P", dau_hieu=f"SKILL.md: U+{ord(ky_tu):04X} ở dòng 5")

    def test_chu_that_khong_bi_coi_la_an(self):
        self.ghi("mau/SKILL.md", DAU + "❤️ ☎︎ 1️⃣ ⚠️ ©️ 👨‍👩‍👧 🏳️‍🌈 👩🏽‍💻 🧎🏽‍♂️‍➡️ 🏴\U000e0067\U000e0062\U000e0065\U000e006e\U000e0067\U000e007f\n"
                 "Tie\u0302\u0301ng Vie\u0323\u0302t to\u0309 ho\u031b\u0323p, cách\u00a0liền, 漢字\u3000仮名\n")
        self.ghi("mau/phu/tệp có dấu.md", "x")
        self.lap()

    def test_emoji_gia(self):
        the = "".join(chr(0xE0000 + ord(c)) for c in "secret") + "\U000e007f"
        for chu, ma in (("\U0001f3f4" + the, "U+E0063"), ("©\u200d©\u200d©", "U+200D"), ("🐻\u200d❅", "U+200D"), ("1\ufe0e", "U+FE0E")):
            with self.subTest(ma):
                self.ghi("mau/SKILL.md", DAU + chu + "\n")
                self.truot("lap", "--phieu", "P", dau_hieu=f"[ky-tu-an] mau: SKILL.md: {ma} ở dòng 5")
        co = " ".join("\U0001f3f4" + "".join(chr(0xE0000 + ord(c)) for c in v) + "\U000e007f" for v in ("gbeng", "gbsct", "gbwls"))
        noi = " ".join(("🏃🏽\u200d♀️\u200d➡️", "🐦\u200d🔥", "🐦\u200d⬛", "🏳️\u200d⚧️", "❤️\u200d🩹", "⛓️\u200d💥", "👩\u200d⚕️", "🐻\u200d❄️", "🙂\u200d↔️"))
        self.ghi("mau/SKILL.md", DAU + f"{co} {noi} 1\ufe0e\u20e3 ©\ufe0e ✈\ufe0e 🇻🇳\n")
        self.lap()

    def test_ten_tep_co_ky_tu_an(self):
        self.ghi("mau/phu/a\u202etxt.py", "1")
        self.truot("lap", "--phieu", "P", dau_hieu="[ky-tu-an] mau: tên tệp phu/a\\u202etxt.py")

    def test_git_trong_skill(self):
        self.ghi(".git/config", "x")
        self.lap()
        self.ghi("mau/phu/.git/x.py", "1")
        self.truot("kiem", dau_hieu="[git-trong-skill] mau/phu/.git")

    def test_bo_dem_chi_duoc_chua_pyc(self):
        self.ghi("mau/__pycache__/a.pyc", b"\0")
        self.lap()
        self.ghi("mau/__pycache__/a.py", "1")
        self.truot("kiem", dau_hieu="[bo-dem] mau/__pycache__/a.py")
        (self.goc / "mau/__pycache__/a.py").unlink()
        self.noi("mau/__pycache__/noi")
        self.truot("kiem", dau_hieu="[lien-ket-tuong-trung] mau/__pycache__/noi")

    def test_lien_ket_giao_thuc(self):
        for dich, dau_hieu in (("file:///a/b.ini", "chỉ nhận http"), ("javascript:x", "chỉ nhận http"),
                               ("vscode://file/a", "chỉ nhận http"), ("//may/chung/x.md", "trỏ ra ngoài"),
                               ("\\\\may\\chung", "trỏ ra ngoài")):
            with self.subTest(dich):
                self.ghi("mau/SKILL.md", DAU + f"[x]({dich})\n")
                self.truot("lap", "--phieu", "P", dau_hieu=dau_hieu)
        self.ghi("mau/SKILL.md", DAU + "[a](https://example.com) [b](HTTP://example.com) [c](mailto:x) [d](#mau)\n")
        self.lap()

    def test_ban_ke_sai_hang(self):
        self.lap()
        goc = json.loads(self.ban_ke.read_text(encoding="utf-8"))
        hang = goc["skill"]["mau"]["tep"]
        ma = "0" * 64
        for hong in (hang + [hang[-1]], hang + [[hang[-1][0], 1, ma]], hang[::-1], [["SKILL.md", 12]], ["abc"], [],
                     [["SKILL.md", -1, ma]], [["SKILL.md", True, ma]], [["SKILL.md", 1, "x"]], {"a": 1}):
            with self.subTest(str(hong)[:60]):
                goi = json.dumps([goc["luoc_do"], hong], ensure_ascii=False, separators=(",", ":"))
                goc["skill"]["mau"] |= {"tep": hong, "ma": hashlib.sha256(goi.encode()).hexdigest()}
                self.ban_ke.write_bytes((json.dumps(goc, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode())
                self.truot("kiem", dau_hieu="Bản kê hỏng", ma_thoat=2)

    def test_ban_ke_trong_skill(self):
        self.lap()
        for cho in ("mau/ban-ke.json", "mau/phu/ban-ke.json"):
            self.ban_ke = self.goc / cho
            for lenh in (["lap", "--phieu", "P"], ["kiem"]):
                self.truot(*lenh, dau_hieu="Đặt bản kê ngoài thư mục skill", ma_thoat=2)
        self.ban_ke = self.goc / "ban-ke.json"
        self.lap()

    def test_tep_doi_khi_dang_doc(self):
        spec = importlib.util.spec_from_file_location("kiem_skill", LENH)
        mo_dun = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mo_dun)
        tep = self.goc / "mau/scripts/chay.py"
        doc_that = Path.read_bytes
        self.assertEqual(mo_dun.doc_tep(tep), b"print(1)\n")

        def doc_roi_doi(duong_dan):
            du_lieu = doc_that(duong_dan)
            tt = os.stat(duong_dan)
            os.utime(duong_dan, ns=(tt.st_atime_ns, tt.st_mtime_ns + 10**9))  # cùng số byte, chỉ khác giờ sửa
            return du_lieu

        with mock.patch.object(Path, "read_bytes", doc_roi_doi), self.assertRaisesRegex(mo_dun.LoiDauVao, "đổi khi đang đọc"):
            mo_dun.doc_tep(tep)

    def test_goc_sai(self):
        self.goc = self.goc / "mau"
        self.truot("lap", "--phieu", "P", dau_hieu="chứa thẳng SKILL.md", ma_thoat=2)
        self.goc = self.goc / "phu"
        self.truot("kiem", dau_hieu="Không thấy SKILL.md", ma_thoat=2)
        self.goc = self.goc / "khong-co"
        self.truot("kiem", dau_hieu="Không đọc được", ma_thoat=2)

    def test_bo_dem_python_duoc_bao(self):
        self.lap()
        self.ghi("mau/scripts/__pycache__/chay.pyc", b"\0")
        self.assertIn("KHÔNG BĂM mau/scripts/__pycache__", self.dat("kiem"))


if __name__ == "__main__":
    unittest.main()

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

    def khai(self, *dong, ten="mau/SKILL.md", loi=(), nhac=()):
        """Ghi frontmatter rồi so đúng bộ mã LỖI và NHẮC."""
        with self.subTest(ten=ten, dong=dong):
            dau = "name: mau\ndescription: x\n" if ten == "mau/SKILL.md" else ""
            self.ghi(ten, "---\n" + dau + "\n".join(dong) + "\n---\n")
            self.ban_ke.unlink(missing_ok=True)
            ma, ra = self.chay("lap", "--phieu", "P")
            self.assertEqual(ma, int(bool(loi)), ra)
            for muc, can in (("LỖI", loi), ("NHẮC", nhac)):
                self.assertEqual(tuple(d.split("[")[1].split("]")[0] for d in ra.splitlines() if d.startswith(muc)), tuple(can), ra)
            return ra

    def test_truong_la(self):
        self.khai("when_to_use: y", "argument-hint: z", "paths: a/**", "metadata:\n  globs: x", "license: MIT")
        self.assertIn("gần giống allowed-tools", self.khai("allowedTools: Read", nhac=["truong-la"]))
        self.khai("when-to-use: y", "tools: Read", nhac=["truong-la"] * 2)
        self.khai()
        for ten, dung, sai in (("commands/a.md", "allowed-tools: Read", "name: a"), ("commands/con/a.md", "model: opus", "paths: x"),
                               ("agents/a.md", "tools: Read\ndisallowedTools: Bash", "allowedTools: Read"),
                               ("rules/a.md", "paths:\n  - x/**", "globs: x")):
            self.khai(dung, ten=ten)
            self.khai(sai, ten=ten, nhac=["truong-la"])
            self.khai("- hỏng", "x", ten=ten, nhac=["khong-doc-duoc"])
            self.ghi(ten, "# Không có frontmatter\n")
            self.assertNotIn("NHẮC", self.dat("kiem"))
        # Thư mục cùng tên nằm trong skill hoặc sâu hơn gốc thì không phải khai báo của Claude Code.
        self.khai("la: x", ten="mau/agents/a.md")
        self.khai("la: x", ten="tai-lieu/agents/a.md")
        self.ghi("agents/con/SKILL.md", DAU.replace("mau", "con"))
        self.khai("la: x", ten="agents/con/a.md")

    def test_kich_hoat_chet(self):
        self.khai("disable-model-invocation: true", "user-invocable: false", loi=["kich-hoat-chet"])
        self.khai("disable-model-invocation: Yes", "user-invocable: OFF", loi=["kich-hoat-chet"])
        self.khai("disable-model-invocation: true")
        self.khai("user-invocable: false")
        self.khai("disable-model-invocation: false", "user-invocable: false")
        self.khai("disable-model-invocation: true", "user-invocable: true")
        self.khai("disable-model-invocation: có", "user-invocable: false", nhac=["khong-doc-duoc"])
        self.khai("disable-model-invocation: true # tạm", "user-invocable: false", nhac=["khong-doc-duoc"])
        self.khai()
        self.khai("disable-model-invocation: 1", "user-invocable: 0", ten="commands/a.md", loi=["kich-hoat-chet"])

    def test_co_bat_tat_khong_doc_chac(self):
        self.khai("disable-model-invocation: [true]", "user-invocable: false", nhac=["khong-doc-duoc"])
        for gt in (" [true, true]", " []", "", " null", " ~", "\n  - true", "\n- true", ' "[true]"', " >-\n  true\n # note"):
            self.khai("disable-model-invocation:" + gt, "user-invocable: false", nhac=["khong-doc-duoc"])
        self.khai("user-invocable: [bad", nhac=["khong-doc-duoc"])
        self.khai("disable-model-invocation: false", "user-invocable: [bad", nhac=["khong-doc-duoc"])
        self.khai("disable-model-invocation: [bad", "user-invocable: [bad", nhac=["khong-doc-duoc"] * 2)
        self.khai("disable-model-invocation: true", "# ghi chú", "", 'user-invocable: "false"', loi=["kich-hoat-chet"])

    def test_khai_bao_khong_phai_utf8(self):
        self.ghi("commands/a.md", b"---\ndescription: a\xffc\n---\n")
        self.assertIn("NHẮC [khong-doc-duoc] commands/a.md: không phải UTF-8", self.dat("lap", "--phieu", "P"))
        self.ghi("mau/SKILL.md", DAU.encode() + b"\xff")  # skill đã có LỖI utf-8 thì không nhắc trùng
        ma, ra = self.chay("kiem")
        self.assertEqual((ma, ra.count("NHẮC ["), ra.count("LỖI [utf-8]")), (1, 1, 1), ra)

    def test_do_mo_ta_khong_doc_chac(self):
        self.ghi("tot/SKILL.md", "---\nname: tot\ndescription: abcd\n---\n")
        self.assertEqual(self.do()[0], 0)
        dau = len("Làm việc mẫu.") + 4
        for mo_ta in ("|-\n  ab\n\n  cd", ">-\n  abc\n # note", ">-\n  abc\n# note", ">-\n  abc\n  # note", "|\n  ab\n    cd", ">-\n  ab \n  cd", "|\n\n  ab",
                      ">-", ">+\n  ab\n", "[abc, def]", "[abc]", '["abc"]', "[]", "", "null", "~", '""', "\n  - abc", "\n- abc", "abc\n\n\n  def",
                      "abc\nwhen_to_use: [d]", "abc\nwhen_to_use:", b"a\xffc"):
            with self.subTest(mo_ta=mo_ta):
                self.ghi("thu/SKILL.md", b"---\nname: thu\ndescription: " + (mo_ta if isinstance(mo_ta, bytes) else mo_ta.encode()) + b"\n---\n")
                ma, ra = self.do()
                self.assertEqual((ma, ra.count("KHÔNG ĐỌC ĐƯỢC, chưa tính: thu: ")), (2, 1), ra)
                self.assertIn(f"{dau} ký tự mô tả của 2 skill", ra)
        for mo_ta, so in (("|-\n  ab\n  cd", 5), (">\n  ab\n  cd", 5), ("ab\n  cd", 5), ("ab\n# note\n", 2), ('"[a, b]"', 6), ("'~'", 1), ('"a\n  # b"', 5)):
            with self.subTest(mo_ta=mo_ta):
                self.ghi("thu/SKILL.md", f"---\nname: thu\ndescription: {mo_ta}\nmodel: opus\n---\n")
                ma, ra = self.do()
                self.assertEqual(ma, 0, ra)
                self.assertIn(f"{dau + so} ký tự mô tả của 3 skill", ra)

    def test_cong_cu_mo_toang(self):
        for gt in (" Bash", " Read, Bash(*)", " Read Write(*)", ' "Edit(*)"', " [Read, Bash]", "\n  - Read\n  - Bash(*)", "\n- Bash",
                   " Bash(git add *) Bash", " >-\n  Read\n  Bash", ' ["Read", "Bash"]', " Bash\n# chú thích"):
            self.khai("allowed-tools:" + gt, "model: opus", nhac=["mo-toang"])
        for gt in (" Read Write Edit", " Bash(git add *) Bash(git status *)", " Bash(git:*), Read", " [Bash(ls *), Read]", "\n  - Bash(npm test)",
                   " BashOutput", " Bash(**)", ""):
            self.khai("allowed-tools:" + gt, "model: opus")
        for gt in (' Bash("a (b)" *)', " ['Bash']", ' ["Bash", 1]', "\n# chú thích\n- Bash", " [Bash(a, b)]", "\n  # chú thích\n  - Bash", "\n  - Bash: x", " Bash # tạm", "\n  a: Bash", " &x Bash", "\n  - Read\n    - Bash", " >-\n  Read\n # Bash"):
            self.khai("allowed-tools:" + gt, "model: opus", nhac=["khong-doc-duoc"])

    def test_do_mo_ta(self):
        def skill(ten, *dong):
            self.ghi(f"{ten}/SKILL.md", "---\nname: x\n" + "\n".join(dong) + "\n---\n")
        for i in range(1, 7):
            skill(f"s{i}", "description: " + "ă" * i * 10)
        skill("mau", "description: abc", "when_to_use: >-\n  de\n  f")
        skill("tay", "description: " + "x" * 500, "disable-model-invocation: true")
        skill("an", "description: abcd", "user-invocable: false")
        ma, ra = self.do()
        self.assertEqual(ma, 0, ra)
        self.assertEqual(ra.splitlines(), ["221 ký tự mô tả của 8 skill tự kích hoạt; 9 skill trong gốc.",
                                           "    60 s6", "    50 s5", "    40 s4", "    30 s3", "    20 s2"])
        skill("nhom/a", "description: ab")
        skill(".rac/b", "description: " + "y" * 700)
        skill("nhom/.tam/c", "description: " + "y" * 70)
        self.assertIn("Không cộng thư mục ẩn: 770 ký tự của 2 skill.\n    60 s6", self.do()[1])
        skill("hong", "description: Dùng khi: x")
        skill("thieu", "model: opus")
        self.noi("lien")
        ma, ra = self.do()
        self.assertEqual((ma, ra.count("KHÔNG ĐỌC ĐƯỢC, chưa tính")), (2, 3), ra)
        self.assertIn("223 ký tự", ra)

    def do(self):
        kq = subprocess.run([sys.executable, "-I", str(LENH), "do-mo-ta", str(self.goc)], capture_output=True, encoding="utf-8")
        return kq.returncode, kq.stdout + kq.stderr

    def test_lien_ket(self):
        for dich, dau_hieu in (("thieu.md", "không có thieu.md"), ("Phu/a.md", "không có Phu/a.md"),
                               ("../hai/x.md", "trỏ ra ngoài"), ("/etc/x", "trỏ ra ngoài"), ("<co cach.md>", "không có co cach.md")):
            self.ghi("mau/SKILL.md", DAU + f"[x]({dich})\n")
            self.truot("lap", "--phieu", "P", dau_hieu=dau_hieu)
        self.ghi("mau/SKILL.md", DAU + "[x](phu) `[y](thieu.md)`\n```\n[z](thieu.md)\n```\n")
        self.dat("lap", "--phieu", "P")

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

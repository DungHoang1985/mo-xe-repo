"""Phép thử kiểm toàn vẹn skill. Chạy: python -I scripts/thu_kiem_skill.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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

    def test_long_nhau_va_ten_viet_thuong(self):
        self.ghi("mau/con/SKILL.md", DAU.replace("mau", "con"))
        self.truot("lap", "--phieu", "P", dau_hieu="[long-nhau]")
        (self.goc / "mau/con/SKILL.md").unlink()
        self.ghi("hai/skill.md", DAU.replace("mau", "hai"))
        self.truot("lap", "--phieu", "P", dau_hieu="[ten-tep]")

    def test_lien_ket_tuong_trung(self):
        ngoai = self.goc.parent / "ngoai"
        ngoai.mkdir()
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(self.goc / "mau" / "noi"), str(ngoai)],
                           check=True, capture_output=True)
        else:
            (self.goc / "mau/noi").symlink_to(ngoai)
        self.truot("lap", "--phieu", "P", dau_hieu="[lien-ket-tuong-trung] mau/noi")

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

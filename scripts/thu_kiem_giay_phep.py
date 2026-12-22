"""Phép thử cổng giấy phép. Chạy: python -I scripts/thu_kiem_giay_phep.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LENH = Path(__file__).resolve().with_name("kiem_giay_phep.py")
MIT = """MIT License

Copyright (c) 2026 Người Mẫu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
SPDX = "SPDX-License-" + "Identifier: "


class CongGiayPhep(unittest.TestCase):
    def chay(self, tep, chinh_sach=None):
        with tempfile.TemporaryDirectory() as tam:
            goc = Path(tam)
            for ten, noi_dung in tep.items():
                (goc / ten).parent.mkdir(parents=True, exist_ok=True)
                (goc / ten).write_bytes(noi_dung if isinstance(noi_dung, bytes) else noi_dung.encode("utf-8"))
            if chinh_sach is not None:
                (goc / "giay-phep.json").write_text(json.dumps(chinh_sach), encoding="utf-8")
            subprocess.run(["git", "init", "-q", tam], check=True)
            subprocess.run(["git", "-C", tam, "-c", "core.autocrlf=false", "add", "-A"], check=True)
            kq = subprocess.run([sys.executable, "-I", str(LENH), tam], capture_output=True, encoding="utf-8")
        return kq.returncode, kq.stdout + kq.stderr

    def qua(self, tep, chinh_sach=None):
        ma, ra = self.chay(tep, chinh_sach)
        self.assertEqual(ma, 0, ra)
        return ra

    def truot(self, tep, *dau_hieu, chinh_sach=None, ma_thoat=1):
        ma, ra = self.chay(tep, chinh_sach)
        self.assertEqual(ma, ma_thoat, ra)
        for d in dau_hieu:
            self.assertIn(d, ra)
        return ra

    def test_mit_nguyen_van_qua(self):
        self.qua({"vendor/a/LICENSE": MIT, "vendor/a/a.js": "1"})
        self.qua({"LICENSE.md": "# The MIT License (MIT)\r\n" + MIT.split("\n", 1)[1].replace("\n", "\r\n")})

    def test_mit_cua_hang_ai_van_la_mit(self):
        self.qua({"LICENSE": MIT.replace("Người Mẫu", "Anthropic, PBC")})

    def test_mit_them_dieu_khoan_bi_chan(self):
        self.truot({"LICENSE": MIT + "\nCompanies with more than ten staff must pay.\n"}, "[vàng] CHẶN", "MIT-sửa-đổi")

    def test_dieu_khoan_giau_trong_dong_ban_quyen(self):
        self.truot({"LICENSE": MIT.replace("Người Mẫu", "X. Commercial use requires payment")}, "MIT-sửa-đổi")

    def test_loai_tru_ai_do(self):
        self.truot({"LICENSE": "MIT + NO CLAUDE License\n" + MIT}, "[đỏ] CHẶN", "loại-trừ-AI")
        self.truot({"LICENSE": MIT + "\nNo rights are granted to OpenAI, which is excluded.\n"}, "[đỏ] CHẶN")
        self.truot({"a.py": f"# {SPDX}LicenseRef-MITNC-1.0\n"}, "[đỏ] CHẶN")
        self.truot({"NOTICE": "Licensed under MITNC-1.0\n"}, "[đỏ] CHẶN")

    def test_giay_phep_khac_vang(self):
        for chu, ten in (("GNU AFFERO GENERAL PUBLIC LICENSE", "AGPL"), ("Attribution-NonCommercial 4.0", "CC-BY-NC"),
                         (MIT + "\nCommons Clause", "Commons-Clause"),
                         ("Mozilla Public License\n... GNU Affero General Public License", "MPL"), ("Giấy phép tự viết", "không-nhận-ra")):
            self.truot({"COPYING": chu}, "[vàng] CHẶN", f"| {ten} |")

    def test_spdx(self):
        for bt in ("MIT", "MIT OR AGPL-3.0-only", "(MIT AND ISC)", "Apache-2.0 WITH LLVM-exception"):
            self.qua({"a.c": f"/* {SPDX}{bt} */\n"})
        for bt in ("AGPL-3.0-only", "MIT AND AGPL-3.0-only", "MIT AND (ISC OR", "LicenseRef-MIT", "MIT OR"):
            self.truot({"a.c": f"/* {SPDX}{bt} */\n"}, "[vàng] CHẶN")

    def test_nhung_thieu_giay_phep(self):
        self.truot({"vendor/a/a.js": "1"}, "nhúng-thiếu-giấy-phép")
        self.truot({"third_party/le.js": "1"}, "nhúng-thiếu-giấy-phép")
        self.truot({"vendor/a/LICENSE": MIT, "vendor/b/b.js": "1"}, "vendor/b |")

    def test_package_json(self):
        self.qua({"package.json": '{"name":"cua-minh"}', "x/package.json": '{"name":"x","license":"ISC"}'})
        self.truot({"x/package.json": '{"name":"x"}'}, "không-khai-giấy-phép")
        self.truot({"x/package.json": '{"license":"SEE LICENSE IN a"}'}, "[vàng] CHẶN")
        self.truot({"x/package.json": "{"}, "manifest-hỏng")

    def test_khoa_npm(self):
        def khoa(**goi):
            return {"package-lock.json": json.dumps({"packages": {"": {}, "node_modules/a": {"version": "1.0.0", **goi}}})}
        self.qua(khoa(license="MIT"))
        self.truot(khoa(license="GPL-3.0-only"), "#a@1.0.0", "GPL-3.0-only")
        self.truot(khoa(), "không-khai-giấy-phép")

    def test_toml(self):
        self.qua({"x/pyproject.toml": '[project]\nname="x"\nlicense="MIT"\n', "Cargo.toml": '[package]\nname="y"\n'})
        self.truot({"x/pyproject.toml": '[project]\nname="x"\nlicense={text="GPL"}\n'}, "[vàng] CHẶN")
        self.truot({"x/Cargo.toml": '[package]\nname="y"\n'}, "không-khai-giấy-phép")

    def test_ngoai_le(self):
        tep = {"vendor/a/COPYING": "Giấy phép tự viết"}
        van_tay = self.truot(tep).split("vân tay ")[1].split()[0]
        nl = {"duong_dan": "vendor/a/COPYING", "giay_phep": "không-nhận-ra", "van_tay": van_tay,
              "ly_do": "mẫu", "nguoi_duyet": "mẫu", "het_han": "2999-01-01"}
        self.assertIn("qua nhờ ngoại lệ", self.qua(tep, {"ngoai_le": [nl]}))
        self.truot(tep, "ngoại lệ hết hạn", chinh_sach={"ngoai_le": [nl | {"het_han": "2020-01-01"}]})
        self.truot({"vendor/a/COPYING": "Đã đổi"}, "không còn khớp", chinh_sach={"ngoai_le": [nl]})
        self.truot(tep, "Chính sách", chinh_sach={"ngoai_le": [nl | {"ly_do": " "}]}, ma_thoat=2)
        self.truot(tep, "Chính sách", chinh_sach={"bo_qua": []}, ma_thoat=2)

    def test_do_khong_nhan_ngoai_le(self):
        tep = {"COPYING": "GNU AFFERO GENERAL PUBLIC LICENSE"}
        ra = self.truot(tep, "[đỏ] CHẶN", chinh_sach={"do_them": ["AGPL*"]})
        nl = {"duong_dan": "COPYING", "giay_phep": "AGPL", "van_tay": ra.split("vân tay ")[1].split()[0],
              "ly_do": "mẫu", "nguoi_duyet": "mẫu", "het_han": "2999-01-01"}
        self.qua(tep, {"ngoai_le": [nl]})
        self.truot(tep, "đỏ không nhận ngoại lệ", chinh_sach={"do_them": ["AGPL*"], "ngoai_le": [nl]})

    def test_noi_ro_phan_chua_kiem(self):
        self.assertIn("CHƯA KIỂM requirements.txt", self.qua({"requirements.txt": "a==1\n"}))

    def test_kho_rong_khong_duoc_coi_la_dat(self):
        self.truot({}, "không có tệp nào", ma_thoat=2)

    @unittest.skipUnless(sys.platform == "linux", "dùng bộ giấy phép có sẵn của Debian/Ubuntu")
    def test_van_ban_that_tren_ubuntu(self):
        kho = Path("/usr/share/common-licenses")
        self.qua({"LICENSE": (kho / "Apache-2.0").read_bytes()})
        for ten, nhan in (("GPL-3", "GPL"), ("LGPL-3", "LGPL"), ("MPL-2.0", "MPL")):
            self.truot({"LICENSE": (kho / ten).read_bytes()}, "[vàng] CHẶN", f"| {nhan} |")


if __name__ == "__main__":
    unittest.main()

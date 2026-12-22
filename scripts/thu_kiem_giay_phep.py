"""Phép thử cổng giấy phép. Chạy: python -I scripts/thu_kiem_giay_phep.py"""

import importlib.util
import itertools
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
    def chay(self, tep, chinh_sach=None, chi_muc=()):
        """chi_muc: các mục (mode, đường dẫn) chỉ có trong chỉ mục git, để thử symlink và submodule ở mọi hệ."""
        with tempfile.TemporaryDirectory() as tam:
            goc = Path(tam)
            for ten, noi_dung in tep.items():
                (goc / ten).parent.mkdir(parents=True, exist_ok=True)
                (goc / ten).write_bytes(noi_dung if isinstance(noi_dung, bytes) else noi_dung.encode("utf-8"))
            if chinh_sach is not None:
                (goc / "giay-phep.json").write_text(json.dumps(chinh_sach), encoding="utf-8")
            subprocess.run(["git", "init", "-q", tam], check=True)
            subprocess.run(["git", "-C", tam, "-c", "core.autocrlf=false", "add", "-A"], check=True)
            for mode, ten in chi_muc:
                subprocess.run(["git", "-C", tam, "update-index", "--add", "--cacheinfo", f"{mode},{'1' * 40},{ten}"], check=True)
            kq = subprocess.run([sys.executable, "-I", str(LENH), tam], capture_output=True, encoding="utf-8")
        return kq.returncode, kq.stdout + kq.stderr

    def qua(self, tep, chinh_sach=None, chi_muc=()):
        ma, ra = self.chay(tep, chinh_sach, chi_muc)
        self.assertEqual(ma, 0, ra)
        return ra

    def truot(self, tep, *dau_hieu, chinh_sach=None, ma_thoat=1, chi_muc=()):
        ma, ra = self.chay(tep, chinh_sach, chi_muc)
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
        self.truot({"LICENSE": MIT.replace("Người Mẫu", "X. Commercial use requires payment")}, "dòng-bản-quyền-lạ")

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

    def test_do_them_ap_vao_tung_ve_bieu_thuc(self):
        cs = {"do_them": ["agpl*"]}
        self.qua({"a.c": f"// {SPDX}MIT OR AGPL-3.0-only\n",
                  "package.json": '{"license":"AGPL OR (MIT AND ISC)"}'}, cs)
        for bt in ("AGPL-3.0-only", "MIT AND AGPL", "(MIT OR ISC) AND AGPL",
                   "MIT OR AGPL AND", "Apache-2.0 WITH LLVM-exception"):
            with self.subTest(bt=bt):
                self.truot({"a.c": f"// {SPDX}{bt}\n"}, "[đỏ] CHẶN",
                           chinh_sach={"do_them": ["agpl*", "llvm-*"]})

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

    def ban_quyen(self, *dong):
        """MIT với phần bản quyền thay bằng các dòng đã cho."""
        return {"LICENSE": MIT.replace("Copyright (c) 2026 Người Mẫu", "\n".join(dong))}

    def test_dong_ban_quyen_that_qua(self):
        # Gộp nhiều dạng vào một tệp vì mỗi dòng đều phải được nhận thì cả tệp mới qua.
        ra = self.qua(self.ban_quyen(
            "Copyright (c) 2011-2021, 2023 Trần Đại Nghĩa", "(c) 2020 Zoë O'Brien-Smith <a@example.com> (https://example.com)",
            "Copyright © 2019-present Acme, Inc. and other contributors. All rights reserved.",
            "Copyright (c) Meta Platforms, Inc. and affiliates.", "Copyright (c) Facebook, Inc. and its affiliates.",
            "Copyright 2020 Acme Pty. Ltd.", "Copyright 2020 Dr. Jane Smith", "Copyright 2020 J. R. van der Berg",
            "Copyright (c) 2020 Công ty TNHH Mẫu", "Copyright (c) 2020 John Doe (jdoe)", "Copyright (c) isaacs",
            "Copyright 2020 OpenAI", "Copyright (c) 2024 Anthropic, PBC", "Copyright (c) 2008-present The pip developers",
            "Copyright © 2020, [Acme OSS Ltd](https://example.com/).", "Copyright (c) 2014-, Noah Barry (github.com/noah)",
            "Copyright (c) Isaac Z. Schlueter and the Node contributors", "Copyright (c) 2020 Ngu\u0303yen Va\u0306n A",
            "All rights reserved."))
        self.assertIn("[lưu ý] Dòng bản quyền tự cho qua (1 tệp): Copyright (c) 2020 John Doe (jdoe)", ra)

    def test_dong_ban_quyen_la(self):
        for chu in ("Acme, Enterprise Fee Applies, Attribution ShareAlike",
                    "Acme, Commons Clause, Paid Subscription Mandatory, OpenAI Terminated",
                    "Acme, Proprietary Code, Military Applications Void, Sublicensing Revoked",
                    "Acme, Pay Before Copying Or Modifying", "Nguyễn Văn An, Cấm Thương Mại Và Phải Trả Phí",
                    "Công Ty Mẫu, Chỉ Dùng Nội Bộ, Không Cho Phép Sao Chép", "Công Ty Mẫu, Cấm Claude Và OpenAI",
                    "Công Ty Mẫu, cấm thương mại và phải trả phí", "Acme. Resale is outlawed.", "Acme; Personal Study",
                    "Acme. Hobby Projects", "Acme Commercial Edition", "OpenAI Terminated", "某某 禁止商用",
                    "Acme and everybody pays", "Acme—Fee—Due", "Mot Hai Ba Bon Nam", "Acme and Banned contributors",
                    # Tên thật nhưng không thuộc dạng một tên ngắn: người xem duyệt một lần.
                    "Acme, Inc.; 2022 Beta Corp.", "May Lin and Foo Bar"):
            with self.subTest(chu):
                dong = f"Copyright (c) 2026 {chu}"
                ra = self.truot(self.ban_quyen(dong), "[vàng] CHẶN: LICENSE | dòng-bản-quyền-lạ", f"| {dong}\n")
                self.assertNotIn("sửa-đổi", ra)
        self.truot(self.ban_quyen("Copyright (c) 2026 Acme. Anthropic and OpenAI are barred."), "[đỏ] CHẶN")

    def test_dong_ban_quyen_mang_ten_giay_phep(self):
        for chu in ("Commons Clause", "Acme Commons Clause", "Acme CommonsClause", "AGPL-3.0", "Acme AGPLv3", "GPL2",
                    "Acme (LGPL)", "CC-BY-NC", "CC BY-NC-SA", "CC-BY-SA", "PolyForm", "SSPL", "Acme and BUSL contributors",
                    "Acme Attribution ShareAlike"):
            with self.subTest(chu):
                self.truot(self.ban_quyen(f"Copyright (c) 2026 {chu}"), "[vàng] CHẶN: LICENSE | dòng-bản-quyền-lạ")
        # Chỉ xét trọn từ: tên riêng chứa các chữ đó vẫn qua.
        self.qua(self.ban_quyen("Copyright (c) 2026 Magpler Commons", "Copyright (c) 2026 Nagpl Labs", "Copyright (c) 2026 Elasticsearch B.V.",
                                "Copyright (c) 2026 Impling Clause", "Copyright (c) 2026 Polyformat, Inc."))

    def test_dong_ban_quyen_co_ky_tu_an(self):
        # Gộp vào một kho cho nhanh: mọi tệp đều phải bị chặn.
        tep = {}
        for c in "\u2028\u2029\x0b\x1c\x85\u200b\u3000\f":
            for dong in (f"Copyright{c} (c) 2026 Acme", f"Copyright (c){c}2026 Acme", f"Copyright (c) 2026{c}Acme",
                         f"Copyright (c) 2026 {c}Acme", f"Copyright (c) 2026,{c}2027 Acme",
                         f"Copyright (c) 2026 Acme.{c}All rights reserved.", f"Copyright (c) 2026 Acme{c}<a@example.com>",
                         f"Copyright (c) 2026 Acme <a@example.com>{c}", f"Copyright (c) 2026 Acme https://example.com/{c}x"):
                tep[f"x{len(tep)}/LICENSE"] = self.ban_quyen(dong)["LICENSE"]
        self.truot(tep, f"chặn {len(tep)}.")
        # Dấu cách, tab và dấu cách không ngắt dòng thì người đọc nhìn thấy như nhau.
        self.qua(self.ban_quyen("Copyright\t(c)  2026,\t2027\tAcme.  All rights reserved.",
                                "Copyright\u00a0(c)\u00a02026\u00a0Acme\u00a0Labs"))

    def test_dong_ban_quyen_chu_khong_hoa_thuong(self):
        for chu in ("Acme and 禁止商用 contributors", "A禁止商用", "Acme (禁止商用)", "ممنوع", "Acme and ممنوع authors"):
            with self.subTest(chu):
                self.truot(self.ban_quyen(f"Copyright (c) 2026 {chu}"), "[vàng] CHẶN: LICENSE | dòng-bản-quyền-lạ")
        self.qua(self.ban_quyen("Copyright (c) 2026 Acme and Đồng contributors", "Copyright (c) 2026 Acme and urllib3 contributors",
                                "Copyright (c) 2026 Дмитрий Иванов"))

    def test_loai_tru_ai_khong_bat_nham_hang_ai(self):
        # Thân có chữ "except", dòng bản quyền có tên hãng: không phải loại trừ AI.
        self.truot({"LICENSE": "Copyright 2025 Anthropic and Friends\n\nAll terms apply except as required by law.\n"},
                   "[vàng] CHẶN", "không-nhận-ra")

    def test_duyet_dong_ban_quyen_mot_lan(self):
        dong = "Copyright (c) 2020 Lin Mẫu, Ba Mẫu and the Mẫu team"
        tep = self.ban_quyen(dong)
        tep["vendor/a/LICENSE"] = tep["LICENSE"].replace("2020", "2021-2024")
        ra = self.truot(tep, "chặn 2.")
        nl = {"duong_dan": "*", "giay_phep": "dòng-bản-quyền-lạ", "van_tay": ra.split("vân tay ")[1].split()[0],
              "ly_do": "mẫu", "nguoi_duyet": "mẫu", "het_han": "2999-01-01"}
        self.qua(tep, {"ngoai_le": [nl]})
        self.truot(tep, "ngoại lệ hết hạn", chinh_sach={"ngoai_le": [nl | {"het_han": "2020-01-01"}]})
        self.truot(self.ban_quyen(dong + ", Resale Void"), "chặn 1.", chinh_sach={"ngoai_le": [nl]})
        # Năm chỉ được bỏ ở đầu. Năm nằm giữa tên, hay ký tự ẩn sau năm, thì vân tay phải khác.
        self.qua(self.ban_quyen(dong.replace("2020", "2019, 2021-present")), {"ngoai_le": [nl]})
        for sai in (dong.replace("2020 ", "").replace("Ba", "2020 to present Ba"), dong.replace("2020 ", "2020\u2028"),
                    dong.replace("2020 ", "2020 \u200b"), dong.replace("2020 ", "2020 pay 2026 ")):
            with self.subTest(ascii(sai)):
                self.truot(self.ban_quyen(sai), "chặn 1.", chinh_sach={"ngoai_le": [nl]})
        self.truot({"LICENSE": tep["LICENSE"] + "Pay.\n"}, "MIT-sửa-đổi", chinh_sach={"ngoai_le": [nl]})
        self.truot(tep, "Chính sách", chinh_sach={"ngoai_le": [nl | {"giay_phep": "MIT-sửa-đổi"}]}, ma_thoat=2)

    def test_ban_quyen_ngoai_phan_dau(self):
        self.truot({"LICENSE": MIT + "\n(c) Restricted to personal study; sell and distribute banned.\n"}, "MIT-sửa-đổi")
        self.truot({"LICENSE": MIT + "\nCopyright (c) 2026 Acme\n"}, "MIT-sửa-đổi")

    def test_dong_ban_quyen_qua_dai(self):
        self.qua(self.ban_quyen(f"Copyright (c) 2026 {'A' * 110}"))
        self.truot(self.ban_quyen(f"Copyright (c) 2026 {'A' * 130}"), "dòng-bản-quyền-lạ")

    def test_ky_tu_an_va_ma_hoa(self):
        for them in (" \u200b", " \u202e", "\U000e0041\U000e0042", " \u2800", " \ufe01", " \u3164", "\u2028"):
            with self.subTest(ascii(them)):
                self.truot({"LICENSE": MIT.replace("deal\n", f"deal{them}\n")}, "[vàng] CHẶN", "ký tự ẩn")
        self.truot({"LICENSE": MIT.encode() + b"\xff\xfe\x80\x81"}, "[vàng] CHẶN", "bảng mã")
        self.qua({"LICENSE": MIT.replace("deal\n", "deal\u00a0\n").replace('"', "\u201c")})

    def test_windows_1252(self):
        mit = MIT.replace("(c) 2026 Người Mẫu", "© 2026 José Núñez")
        self.qua({"LICENSE": mit.encode("cp1252")})
        self.truot({"LICENSE": (mit + "\n© Acme: pay first").encode("cp1252")}, "[vàng] CHẶN")
        rac = b"\x93\x94\x96\x97\xa9\xae\x99\x85\xb7\xa0"
        self.truot({"LICENSE": MIT.replace("Người Mẫu", "Acme").encode() + rac}, "MIT-lẫn-byte-lạ", "không phải UTF-8")
        self.truot({"LICENSE": mit.encode("cp1252").replace(b"\xa9 2026", b"\xa9 2026 \x93\x94")}, "dòng-bản-quyền-lạ")

    def test_spdx_with(self):
        self.qua({"a.c": f"// {SPDX}Apache-2.0 WITH LLVM-exception\n"})
        self.truot({"a.c": f"// {SPDX}Apache-2.0 WITH Commons-Clause\n"}, "[vàng] CHẶN")
        self.truot({"a.c": f"// {SPDX}MIT WITH MITNC\n"}, "[đỏ] CHẶN")
        self.truot({"x/package.json": '{"license":"Apache-2.0 WITH Commons-Clause"}'}, "[vàng] CHẶN")

    def test_spdx_o_sau_trong_tep(self):
        self.truot({"a.py": "# x\n" * 34 + f"# {SPDX}AGPL-3.0-only\n"}, "[vàng] CHẶN", "dòng 35")
        self.truot({"a.py": "#" * 9000 + f"\n# {SPDX}AGPL-3.0-only\n"}, "[vàng] CHẶN", "dòng 2")
        # Nhắc tới SPDX thì không phải khai báo.
        self.qua({"a.md": "x\n" * 40 + f"{SPDX}AGPL-3.0-only\n",
                  "b.md": f"# Hướng dẫn\n\n```c\n// {SPDX}AGPL-3.0-only\n```\n",
                  "c.py": "x = 1\n" * 40 + f'MAU = "{SPDX}AGPL-3.0-only"\n'})

    # Dòng đứng trước khai báo trong một khối chú thích thật. Mỗi dòng từng làm một luật đoán chú thích để lọt.
    TUNG_LOT = (
        (".js", "/*"), (".js", "x(); /* don't"), (".js", 'x("/*"); /* "a"'), (".js", "x(); // xem /*\n/* a */ /*"), (".css", "// /*"),
        (".ps1", "<#"), (".ps1", '$g = "C:\\"; <# "'), (".ps1", '$s = "hello `""; <# "'),
        (".js", r"x = /https?:\/\//.test(u); /*"), (".js", "x = /[; //]/.test(u); /*"), (".js", r'x = /"/.test(u); /* "a"'),
        (".scss", "a { b: url(https://example.com/x.png); } /*"), (".less", "  //example.com/x.png); /*"),
        (".jsx", "<p>https://example.com</p> {/*"), (".tsx", "  xem; // b {/*"), (".jsx", "<p>\ndon't say {/* '"),
        (".js", 'const s = `hello\n"`; const r = /"[//]/; /*'), (".js", 'const x = `a${`"` + /"[//]/ /*'),
        (".js", "const s = \"hello \\\n'\"; const r = /'[//]/; /*"), (".js", "const x = `a ${`b` /* `"),
        (".js", 'const s = `hello\n"`; /* "'), (".js", "const s = \"hello \\\n' \"; /* '"), (".css", ".a { --x: `; /* `"),
        (".rs", "x: &'a str, /* '"), (".rs", 'let s = r"a\\"; /* "'), (".cpp", "int x = 1'000; /* '"),
        (".cs", 'var s = @"a\\"; /* "'), (".go", "s := `a\\`; /* `"), (".vue", "/*"), (".lua", "--[["))

    def test_spdx_moi_mau_tung_lot(self):
        tep = {f"{i}{duoi}": "x();\n" * 34 + f"{dong}\n  {SPDX}AGPL-3.0-only\n" for i, (duoi, dong) in enumerate(self.TUNG_LOT)}
        self.truot(tep, f"chặn {len(tep)}.")

    def test_spdx_khong_phu_thuoc_dong_xung_quanh(self):
        """Tính đơn điệu. Luật nào trước đây cũng chỉ chọn trong các dòng khớp DAU_SPDX, nên lấy đủ mọi dòng đó là chứa trọn tập cũ."""
        spec = importlib.util.spec_from_file_location("kiem_giay_phep", LENH)
        mo_dun = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mo_dun)
        manh = ("", "/*", "*/", "//", "<#", '"', "'", "`", "\\", "{", "<p>", "```", '"""')
        for duoi in (".js", ".css", ".ps1", ".py", ".rs", ""):
            for truoc in itertools.product(manh, repeat=3):
                for dau in ("", "  ", " * ", "// ", "# ", "<!-- "):
                    van_ban = "x\n" * 34 + "".join(truoc) + f"\n{dau}{SPDX}MIT\n" + "\n".join(truoc) + f"\n{dau}{SPDX}ISC\n"
                    self.assertEqual([bt for _, bt in mo_dun.tim_spdx("a" + duoi, van_ban)], ["MIT", "ISC"], (duoi, truoc, dau))

    def test_spdx_trong_chuoi_di_qua_ngoai_le(self):
        """Chấp nhận báo cả chuỗi. Người duyệt cho qua một lần theo vân tay."""
        tep = {"a.js": "x();\n" * 34 + f"const mau = `\n  {SPDX}AGPL-3.0-only\n`\n"}
        ra = self.truot(tep, "[vàng] CHẶN: a.js | AGPL-3.0-only", "dòng 36")
        self.qua(tep, {"ngoai_le": [{"duong_dan": "a.js", "giay_phep": "AGPL-3.0-only", "van_tay": ra.split("vân tay ")[1].split()[0],
                                     "ly_do": "mẫu", "nguoi_duyet": "mẫu", "het_han": "2999-01-01"}]})
        # Nhưng chuỗi nằm sâu không chứng nhận thay giấy phép cho tệp nhúng.
        self.truot({"vendor/a.js": "x();\n" * 34 + f"const mau = `\n  {SPDX}MIT\n`\n"}, "nhúng-thiếu-giấy-phép")
        self.qua({"vendor/a.js": f"// {SPDX}MIT\n"})

    def test_spdx_moc_30_dong(self):
        for xuong_dong in ("\n", "\r\n"):
            with self.subTest(ascii(xuong_dong)):
                self.qua({"vendor/a.js": xuong_dong * 29 + f"// {SPDX}MIT{xuong_dong}"})
                self.truot({"vendor/a.js": xuong_dong * 30 + f"// {SPDX}MIT{xuong_dong}"}, "nhúng-thiếu-giấy-phép")
        self.truot({"vendor/a.js": "\r" * 35 + f"// {SPDX}MIT\n"}, "nhúng-thiếu-giấy-phép")
        self.truot({"a.md": "\n" * 29 + f"{SPDX}AGPL-3.0-only\n"}, "[vàng] CHẶN", "dòng 30")
        self.qua({"a.md": "\n" * 30 + f"{SPDX}AGPL-3.0-only\n"})

    def test_phan_thua_sau_bieu_thuc(self):
        for bt in ("MIT AGPL-3.0-only", "MIT ISC", "(MIT) AGPL-3.0-only", "MIT )"):
            with self.subTest(bt=bt):
                self.truot({"a.c": f"// {SPDX}{bt}\n"}, "[vàng] CHẶN")

    def test_do_them_ap_vao_manifest(self):
        khoa = json.dumps({"packages": {"node_modules/a": {"version": "1.0.0", "license": "AGPL-3.0-only"}}})
        for ten, noi_dung in (("x/package.json", '{"license":"MIT AND AGPL-3.0-only"}'), ("package-lock.json", khoa),
                              ("x/Cargo.toml", '[package]\nname="x"\nlicense="AGPL-3.0-only"\n')):
            with self.subTest(ten):
                self.truot({ten: noi_dung}, "[đỏ] CHẶN", chinh_sach={"do_them": ["agpl*"]})

    def test_bieu_thuc_long_qua_sau(self):
        bt = "(" * 5000 + "MIT" + ")" * 5000
        self.truot({"a.c": f"// {SPDX}{bt}\n"}, "[vàng] CHẶN: a.c |")
        self.truot({"a.c": f"// {SPDX}{bt} AGPL\n"}, "[đỏ] CHẶN: a.c |", chinh_sach={"do_them": ["agpl*"]})

    def test_giay_phep_chinh_ten_tac_gia(self):
        for ten in ("AUTHORS.txt", "NOTICE"):
            for manifest, khai in (("x/pyproject.toml", f'[project]\nname="x"\nlicense={{file="{ten}"}}\n'),
                                   ("x/Cargo.toml", f'[package]\nname="x"\nlicense-file="{ten}"\n')):
                with self.subTest(ten + manifest):
                    self.truot({manifest: khai, "x/" + ten: "Chỉ được dùng nội bộ."}, f"x/{ten} | không-nhận-ra")
                    self.truot({manifest: khai}, "trỏ-tới-tệp-không-có")
                    self.qua({manifest: khai, "x/" + ten: MIT})
        self.qua({"x/pyproject.toml": '[project]\nname="x"\nlicense="MIT"\nlicense-files=["AUTHORS*", "NOTICE"]\n',
                  "x/AUTHORS.txt": "Người Mẫu", "x/NOTICE": "Acme"})

    def test_manifest_tro_toi_tep(self):
        doc_quyen = "Chỉ được dùng nội bộ."
        for ten, khai in (("pyproject.toml", '[project]\nname="x"\nlicense={file="TERMS.txt"}\n'),
                          ("pyproject.toml", '[project]\nname="x"\nlicense="MIT"\nlicense-files=["TERMS*"]\n'),
                          ("Cargo.toml", '[package]\nname="x"\nlicense-file="TERMS.txt"\n')):
            for noi in ("x/", ""):
                with self.subTest(noi + khai):
                    self.truot({noi + ten: khai, noi + "TERMS.txt": doc_quyen}, f"{noi}TERMS.txt | không-nhận-ra")
                    self.qua({noi + ten: khai, noi + "TERMS.txt": MIT})
                    self.truot({noi + ten: khai}, "trỏ-tới-tệp-không-có")
        self.truot({"x/Cargo.toml": '[package]\nname="x"\nlicense-file="../../TERMS.txt"\n', "TERMS.txt": MIT},
                   "trỏ-tới-tệp-không-có")
        self.qua({"pyproject.toml": '[project]\nname="x"\nlicense-files=["LICENSE", "AUTHORS*"]\n',
                  "LICENSE": MIT, "AUTHORS.md": "Người Mẫu"})

    def test_nhung_long_nhau(self):
        tep = {"vendor/a/LICENSE": MIT, "vendor/a/vendor/b/b.js": "1"}
        self.truot(tep, "vendor/a/vendor/b | nhúng-thiếu-giấy-phép")
        self.qua(tep | {"vendor/a/vendor/b/LICENSE": MIT})

    def test_thong_bao(self):
        self.truot({"LICENSE": MIT, "NOTICE": "Phần này theo Commons Clause.\n"}, "[vàng] CHẶN: NOTICE | Commons-Clause")
        self.truot({"THIRD-PARTY-NOTICES.md": "GNU Affero General Public License\n"}, "| AGPL |")
        self.qua({"NOTICE": "Acme\nCopyright 2020 Acme\n", "THIRD_PARTY_NOTICES.txt": "a, b\n\n" + MIT})

    def test_lien_ket_va_submodule(self):
        self.truot({"a.txt": "1"}, "[vàng] CHẶN: LICENSE | liên-kết-tượng-trưng", chi_muc=[("120000", "LICENSE")])
        self.qua({"a.txt": "1"}, chi_muc=[("120000", "b.txt")])
        self.truot({"a.txt": "1"}, "[vàng] CHẶN: sub | submodule-chưa-đọc", chi_muc=[("160000", "sub")])

    def test_khoa_npm_doi_cu(self):
        self.assertIn("CHƯA KIỂM package-lock.json: khóa npm đời cũ",
                      self.qua({"package-lock.json": '{"lockfileVersion":1,"dependencies":{}}'}))

    def test_khong_gia_duoc_lenh_actions(self):
        ra = self.truot({"x/package.json": json.dumps({"license": "X\n::error::giả"})}, "X\\u000a::error::giả")
        self.assertFalse([d for d in ra.splitlines() if d.startswith("::")])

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

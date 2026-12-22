"""Phép thử lưới lọc PR trên kho git tạm. Chạy: python -I scripts/thu_kiem_pr.py"""

import contextlib
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("kiem_pr", Path(__file__).resolve().with_name("kiem_pr.py"))
kiem_pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kiem_pr)
GOI_THAT = kiem_pr.goi
HAI_TEST = "def test_a():\n    assert 1\n\ndef test_b():\n    assert 2\n"
XANH = {"name": "thu", "workflowName": "ci", "status": "COMPLETED", "conclusion": "SUCCESS", "startedAt": "2026-01-02"}


class KiemPr(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tam.cleanup)
        self.kho = Path(tam.name)
        self.git("init", "-q", "-b", "goc")
        self.commit({"thu_x.py": HAI_TEST, "x.test.ts": "it('a', f)\ntest('b', f)\n", "a.txt": "a\n"})
        self.git("switch", "-q", "-c", "nhanh")
        self.ci, self.rieng, self.dau_pr = [XANH], False, None

    def git(self, *lenh):
        return subprocess.run(["git", "-c", "user.name=thu", "-c", "user.email=thu", "-c", "core.autocrlf=false", *lenh],
                              cwd=self.kho, check=True, capture_output=True, encoding="utf-8").stdout.strip()

    def commit(self, tep):
        for ten, noi_dung in tep.items():
            p = self.kho / ten
            if noi_dung is None:
                p.unlink()
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(noi_dung if isinstance(noi_dung, bytes) else noi_dung.encode("utf-8"))
        self.git("add", "-A", "-f")
        self.git("commit", "-q", "-m", "x")

    def gia_gh(self, kho, *lenh):
        if lenh[0] != "gh":
            return GOI_THAT(kho, *lenh)
        if self.ci is None:
            raise kiem_pr.KhongKiemDuoc("không có gh")
        dau = self.dau_pr or self.git("rev-parse", "nhanh")
        return json.dumps({"isPrivate": self.rieng} if lenh[1] == "repo" else {"headRefOid": dau, "statusCheckRollup": self.ci}).encode()

    def chay(self, sha=None, pr=("--pr", "1"), goc="goc", con=""):
        ra = io.StringIO()
        with mock.patch.object(kiem_pr, "goi", self.gia_gh), contextlib.redirect_stdout(ra):
            ma = kiem_pr.main([str(self.kho / con), "--goc", goc, "--sha-bao-cao", self.git("rev-parse", "HEAD") if sha is None else sha, *pr])
        return ma, ra.getvalue()

    def thay(self, ma_thoat, *dau_hieu, **doi_so):
        """Không nêu dấu hiệu thì không được có mục nào."""
        ma, ra = self.chay(**doi_so)
        self.assertEqual(ma, ma_thoat, ra)
        self.assertEqual(sum(d.startswith("[") for d in ra.splitlines()), len(dau_hieu), ra)
        for d in dau_hieu:
            self.assertIn(d, ra)

    def test_pr_sach(self):
        self.commit({"thu_x.py": HAI_TEST + "\ndef test_c():\n    assert 3\n", "x.test.ts": "it('a', f)\ntest('b', f)\nit('c', f)\n"})
        self.thay(0)
        self.thay(0, sha=self.git("rev-parse", "--short=8", "HEAD"))

    def test_sha_bao_cao(self):
        cu = self.git("rev-parse", "HEAD")
        self.commit({"a.txt": "b\n"})
        self.thay(1, "[CHẶN] phép 1: báo cáo ghi", sha=cu)
        self.thay(1, "[CHẶN] phép 1: báo cáo ghi", sha=self.git("rev-parse", "HEAD")[:4])
        self.thay(2, "[KHÔNG KIỂM ĐƯỢC] phép 1: chưa đưa --sha-bao-cao", sha="")

    def test_ci(self):
        self.commit({"a.txt": "b\n"})
        do = XANH | {"conclusion": "FAILURE"}
        for ci in ([do], [], [XANH | {"status": "IN_PROGRESS", "conclusion": ""}], [{"context": "ngoai", "state": "PENDING"}], [do, XANH | {"name": "khac"}]):
            with self.subTest(ci=ci):
                self.ci, self.rieng = ci, False
                self.thay(1, "[CHẶN] phép 1: CI chưa xanh")
                self.rieng = True
                self.thay(0, "[NHẮC] phép 1: CI chưa xanh")
        self.rieng = False
        self.ci = [XANH, XANH | {"name": "bo", "conclusion": "SKIPPED"}, {"context": "ngoai", "state": "SUCCESS"}]
        self.thay(0)
        # Chạy lại đã xanh thì lượt đỏ cũ không chặn, dù GitHub trả theo thứ tự nào.
        for ci in ([XANH, do | {"startedAt": "2026-01-01"}], [do | {"startedAt": "2026-01-01"}, XANH]):
            self.ci = ci
            self.thay(0, "[NHẮC] phép 1: CI có lượt cũ không xanh, đã có lượt sau: thu")
        self.dau_pr = "0" * 40
        self.thay(1, "[CHẶN] phép 1: đầu PR trên GitHub là")
        self.ci = None
        self.thay(2, "[KHÔNG KIỂM ĐƯỢC] phép 1: không đọc được CI")
        self.thay(2, "[KHÔNG KIỂM ĐƯỢC] phép 1: chưa đưa --pr", pr=())

    def test_ci_khong_chac_thi_khong_xanh(self):
        self.commit({"a.txt": "b\n"})
        cho = XANH | {"status": "QUEUED", "conclusion": ""}
        for khac in (*(cho | {"startedAt": gio} for gio in (None, "0001-01-01T00:00:00Z", "2026-01-01")),
                     XANH | {"conclusion": "CANCELLED", "startedAt": None}, XANH | {"conclusion": "FAILURE"}):
            for ci in ([XANH, khac], [khac, XANH]):
                with self.subTest(ci=ci):
                    self.ci = ci
                    self.thay(1, "[CHẶN] phép 1: CI chưa xanh: thu")

    def test_ci_chi_co_viec_bi_bo_qua(self):
        self.commit({"a.txt": "b\n"})
        self.ci = [XANH | {"conclusion": "SKIPPED"}, XANH | {"name": "khac", "conclusion": "NEUTRAL"}]
        self.thay(1, "[CHẶN] phép 1: CI chưa xanh: không có lượt nào thành công")
        self.rieng = True
        self.thay(0, "[NHẮC] phép 1: CI chưa xanh")

    def test_chay_tu_thu_muc_con(self):
        self.commit({"goi/b.txt": "b\n", "x.pyc": b"\0", ".gitignore": "x\n"})
        self.git("update-index", "--assume-unchanged", "a.txt")
        self.git("config", "diff.relative", "true")
        self.thay(1, "[CHẶN] phép 4: assume-unchanged: a.txt", "[CHẶN] phép 6: tệp sinh ra: x.pyc", "[NHẮC] phép 5: đổi .gitignore", con="goi")
        self.assertEqual(self.chay(con="goi"), self.chay())

    def test_giam_so_test(self):
        self.commit({"thu_x.py": HAI_TEST.replace("def test_b", "def bo_b")})
        self.thay(1, "[CHẶN] phép 2: test Python 2 → 1, mất: test_b")
        self.commit({"thu_x.py": HAI_TEST.replace("test_b", "test_moi")})
        self.thay(0, "[NHẮC] phép 2: test Python 2 → 2, mất: test_b")
        self.commit({"thu_x.py": None, "tests/thu_y.py": HAI_TEST})
        self.thay(0)
        self.commit({"tests/thu_y.py": None})
        self.thay(1, "[CHẶN] phép 2: test Python 2 → 0")
        self.commit({"thu_x.py": "def (:\n"})
        self.thay(2, "[KHÔNG KIỂM ĐƯỢC] phép 2: thu_x.py")

    def test_giam_so_test_ts(self):
        self.commit({"x.test.ts": "it('a', f)\n// test('b', f)\n"})
        self.thay(0, "[NHẮC] phép 2: dòng mở test TS/JS 2 → 1")

    def test_bo_qua_test(self):
        # Chỉ nhắc: xfail có thể có điều kiện, và nhắc tới tên chưa chắc là dùng để bỏ test.
        for dau in ("@pytest.mark.skip", '@pytest.mark.xfail(reason="x")', '@pytest.mark.xfail(False, reason="x")', '@unittest.skip("x")',
                    "@unittest.expectedFailure", '@pytest.mark.skipif(x, reason="x")', "@unittest.skipUnless(x, 'x')", "print(pytest.mark.skip)"):
            with self.subTest(dau):
                self.commit({"thu_x.py": f"{dau}\n{HAI_TEST}"})
                self.thay(0, "[NHẮC] phép 3: thêm ")
        self.commit({"thu_x.py": f'X = "@pytest.mark.skip"  # @unittest.skip\n{HAI_TEST}'})
        self.thay(0)

    def test_bo_qua_test_ts(self):
        for dong in ("it.only('a', f)\ntest('b', f)\n", "it('a', f)\ntest.skip('b', f)\n", "it('a', f)\ntest('b', f)\nxit('c', f)\n"):
            with self.subTest(dong):
                self.commit({"x.test.ts": dong})
                self.thay(0, "[NHẮC] phép 3: dòng skip/only/todo TS/JS 0 → 1")

    def test_an_khoi_git_status(self):
        self.commit({"a.txt": "b\n"})
        self.git("update-index", "--assume-unchanged", "a.txt")
        self.thay(1, "[CHẶN] phép 4: assume-unchanged: a.txt")
        self.git("update-index", "--no-assume-unchanged", "a.txt")
        self.git("update-index", "--skip-worktree", "a.txt")
        self.thay(1, "[CHẶN] phép 4: skip-worktree (1 tệp): a.txt")
        self.git("config", "core.sparseCheckout", "true")
        (self.kho / "a.txt").unlink()  # tệp còn trên đĩa thì git tự bỏ dấu
        self.thay(0, "[NHẮC] phép 4: skip-worktree")
        self.git("read-tree", "--empty")
        self.thay(2, "[KHÔNG KIỂM ĐƯỢC] phép 4: chỉ mục git trống")

    def test_doi_cau_hinh(self):
        self.commit({"goi/.gitignore": "x\n", ".github/workflows/ci.yml": "on: push\n", ".github/mau.md": "x\n"})
        self.thay(0, "[NHẮC] phép 5: đổi .github/workflows/ci.yml, goi/.gitignore")

    def test_tep_sinh_ra(self):
        for ten in ("x/__pycache__/a.txt", "a.pyc", "node_modules/a/b.js", ".DS_Store"):
            with self.subTest(ten):
                self.commit({ten: b"\0"})
                self.thay(1, f"[CHẶN] phép 6: tệp sinh ra: {ten}")
                self.git("reset", "-q", "--hard", "goc")
        self.commit({"a.pyc": b"\0", "b.txt": "x\n"})
        self.commit({"a.pyc": None})
        self.thay(0, "[NHẮC] phép 6: tệp sinh ra còn trong lịch sử nhánh, nên gộp squash: a.pyc")
        # PR gỡ tệp sinh ra đã có từ trước thì không bị chặn.
        self.commit({"a.pyc": b"\0"})
        self.git("branch", "-f", "goc", "nhanh")
        self.commit({"a.pyc": None})
        self.thay(0)

    def test_nhi_phan_email_duong_dan_may(self):
        email, duong_dan = "ai@" + "example.invalid", "C:" + "\\demo"
        self.commit({"anh.png": b"\x89PNG\0", "có dấu.md": f"x\n{email}\n", "b.py": f"x = 1\n# {duong_dan}\n", "c.py": "import a.b\n"})
        self.thay(0, "nhị phân: anh.png", "email: có dấu.md, dòng 2", "đường dẫn máy: b.py, dòng 2")
        # Dòng đã có từ trước thì không nhắc lại.
        self.git("branch", "-f", "goc", "nhanh")
        self.commit({"có dấu.md": f"mới\nx\n{email}\n"})
        self.thay(0)

    def test_khong_kiem_duoc_thi_khong_dat(self):
        self.thay(2, "[KHÔNG KIỂM ĐƯỢC] phép 0: không có thay đổi")
        self.thay(2, "[KHÔNG KIỂM ĐƯỢC] phép 0: git merge-base", goc="khong-co")


if __name__ == "__main__":
    unittest.main()

import os
import subprocess
import tempfile
import shutil

class FoundrySandbox:
    """
    Quản lý môi trường Foundry cô lập (Isolated Execution Sandbox).
    Mỗi khi chạy kiểm thử một Smart Contract, chúng ta tạo một thư mục tạm
    chứa cấu hình foundry để chạy code sinh ra từ LLM một cách an toàn.
    """
    def __init__(self):
        # Tạo một thư mục tạm ẩn trong hệ thống (temp folder)
        self.workspace = tempfile.mkdtemp(prefix="poco_sandbox_")
        self._init_foundry()

    def _init_foundry(self):
        # Chạy lệnh forge init để khởi tạo project rỗng
        subprocess.run(["forge", "init", "--no-commit", "--force"], cwd=self.workspace, capture_output=True, shell=True)

    def write_contract(self, filename: str, content: str, is_test: bool = False):
        target_dir = os.path.join(self.workspace, "test" if is_test else "src")
        file_path = os.path.join(target_dir, filename)
        with open(file_path, "w") as f:
            f.write(content)
        return file_path

    def run_tests(self):
        # Chạy forge test, capture lại dòng lỗi và dòng xuất
        result = subprocess.run(
            ["forge", "test"], 
            cwd=self.workspace, 
            capture_output=True, 
            text=True
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr
        }

    def cleanup(self):
        # Xóa thư mục tạm sau khi hoàn tất vòng lặp
        if os.path.exists(self.workspace):
            shutil.rmtree(self.workspace)

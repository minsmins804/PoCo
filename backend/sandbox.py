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
        result = subprocess.run(["forge", "init", "--no-git", "--force"], cwd=self.workspace, capture_output=True, shell=True)
        
        # FIX: Kiểm tra nếu lệnh forge thất bại để báo lỗi rõ ràng thay vì nuốt lỗi
        if result.returncode != 0:
            error_msg = result.stderr.decode('utf-8') if result.stderr else "Lệnh forge không tồn tại hoặc không thể chạy."
            raise RuntimeError(f"[Foundry Error] Không thể khởi tạo Foundry project: {error_msg}. Hãy chắc chắn bạn đã cài đặt Foundry và đưa vào PATH.")

    def write_contract(self, filename: str, content: str, is_test: bool = False):
        target_dir = os.path.join(self.workspace, "test" if is_test else "src")
        
        # Chủ động tạo thư mục nếu nó chưa tồn tại
        os.makedirs(target_dir, exist_ok=True)
        
        file_path = os.path.join(target_dir, filename)
        
        # FIX: Thêm encoding="utf-8" vào hàm open để hỗ trợ tiếng Việt/Unicode
        with open(file_path, "w", encoding="utf-8") as f:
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
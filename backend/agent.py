import asyncio
import os
import re
from groq import AsyncGroq
from dotenv import load_dotenv
from sandbox import FoundrySandbox

# Load biến môi trường từ file .env
load_dotenv()

async def run_poco_workflow(contract_code: str, vulnerability_desc: str, send_log_func):
    """
    Hàm điều phối lõi sử dụng thuật toán tối ưu ngữ cảnh Sliding Window.
    Giúp kiểm soát lượng Token tiêu thụ, khắc phục triệt để lỗi Rate Limit (429) trên Groq.
    """
    MAX_ITERATIONS = 5
    
    # Khởi tạo Groq Client tự động lấy key từ file .env
    client = AsyncGroq(api_key=os.environ.get("GROQ_API_KEY"))
    
    # =========================================================================
    # GIAI ĐOẠN 1: AUTO-DETECTION (TỰ ĐỘNG PHÁT HIỆN LỖ HỔNG NẾU Ô MÔ TẢ TRỐNG)
    # =========================================================================
    if not vulnerability_desc or vulnerability_desc.strip() == "":
        await send_log_func("[AGENT] Ô mô tả trống. Đang tự động quét và phân tích lỗ hổng từ mã nguồn...")
        
        detection_prompt = (
            "Analyze the following vulnerable Smart Contract and provide a single-sentence summary "
            "of its core security vulnerability (e.g., 'Missing access control on mint function allows anyone to mint tokens'). "
            "Do not provide any other text or explanation, just the single-sentence summary.\n\n"
            f"Contract Code:\n```solidity\n{contract_code}\n```"
        )
        
        try:
            detection_res = await client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": detection_prompt}],
                temperature=0.1
            )
            vulnerability_desc = detection_res.choices[0].message.content.strip()
            vulnerability_desc = vulnerability_desc.replace('"', '').replace("'", "")
            await send_log_func(f"[AGENT-DETECTION] Đã tự động phát hiện lỗ hổng: \"{vulnerability_desc}\"")
        except Exception as e:
            vulnerability_desc = "Potential smart contract logic vulnerability"
            await send_log_func(f"[SYSTEM-WARNING] Lỗi tự động phân tích lỗ hổng: {str(e)}. Sử dụng mô tả mặc định.")

    # =========================================================================
    # GIAI ĐOẠN 2: AUTO-EXPLOITATION (VÒNG LẶP TỰ SỬA LỖI TỐI ƯU NGỮ CẢNH)
    # =========================================================================
    await send_log_func("\n[SYSTEM] Đang khởi tạo Workspace Foundry tạm thời (Sandbox)...")
    sandbox = FoundrySandbox()
    
    try:
        # Ghi file contract lỗi vào thư mục src/
        sandbox.write_contract("Vulnerable.sol", contract_code, is_test=False)
        
        await send_log_func(f"[AGENT] Bắt đầu quá trình sinh mã khai thác cho lỗ hổng: {vulnerability_desc}")
        
        # Ngữ cảnh gốc cố định (Base Context)
        base_messages = [
            {
                "role": "system", 
                "content": "You are an expert Smart Contract auditor. Write a Foundry PoC ExploitTest.t.sol for the provided vulnerable contract."
            },
            {
                "role": "user", 
                "content": (
                    f"Vulnerability: {vulnerability_desc}\n\n"
                    f"Contract source code (Saved as 'Vulnerable.sol'):\n```solidity\n{contract_code}\n```\n\n"
                    "CRITICAL INSTRUCTIONS:\n"
                    "1. Inside ExploitTest.t.sol, you MUST import the target contract exactly using: import '../src/Vulnerable.sol';\n"
                    "2. You MUST wrap your complete Solidity code inside a single ```solidity ... ``` block.\n"
                    "3. Do NOT provide any conversational text, explanations, or notes outside the markdown block. Provide ONLY the code.\n"
                    "4. DO NOT use internal struct getters (like vulnerableToken.state()) in your assertions if it causes compilation errors. Assert behavioral effects instead (e.g., changes in balances or execution reverts).\n"
                    "5. VALUE ATTACHMENT: When interacting with functions that accept funds (like payable functions `bid()` or `deposit()`), you MUST attach ether using the `{value: amount}` syntax. Never call them with zero value if it expects a higher bid.\n"
                    "6. STATE VARIABLE GETTERS: Public state variables in Solidity (e.g., `address public currentFrontrunner`) automatically generate a READ-ONLY getter function. You CANNOT assign values to them directly (e.g., `contract.variable = x` is invalid). You must read them using `contract.variable()`.\n"
                    "7. MASTERING FOUNDRY ORACLE FOR DOS/REVERT EXPLOITS: For vulnerabilities causing a transaction to fail or freeze (like DoS / SWC-113), the exploit succeeds WHEN the target function reverts. To make Foundry mark the test as [PASS], you MUST place `vm.expectRevert();` immediately BEFORE the specific call that is expected to fail. Do not place it at the start of the test. Follow this exact flow:\n"
                    "   // Step 1: Successful setup (No expectRevert)\n"
                    "   attackerContract.bid{value: 1 ether}();\n"
                    "   // Step 2: The call that triggers the DoS and crashes\n"
                    "   vm.expectRevert();\n"
                    "   innocentUser.bid{value: 2 ether}();"
                )
            }
        ]
        
        # Các biến lưu trạng thái của vòng lặp trước để phục vụ "Cắt tỉa lịch sử"
        last_generated_code = ""
        latest_error_log = ""
        is_fixing_format = False
        last_raw_explanation = ""

        for i in range(1, MAX_ITERATIONS + 1):
            await send_log_func(f"\n--- [ITERATION {i}/{MAX_ITERATIONS}] ---")
            await send_log_func(f"[AGENT] Đang viết mã khai thác bằng Groq (Llama 3.3 70B - Context Optimized)...")
            
            # Khởi tạo bản sao của ngữ cảnh gốc cho lượt gọi này
            current_messages = base_messages.copy()
            
            # Áp dụng thuật toán Sliding Window nếu không phải vòng lặp đầu tiên
            if i > 1:
                if is_fixing_format:
                    # Nếu vòng trước lỗi không chịu bọc thẻ markdown code
                    current_messages.append({"role": "assistant", "content": last_raw_explanation})
                    current_messages.append({
                        "role": "user", 
                        "content": "CRITICAL ERROR: You did not provide the code inside a ```solidity ... ``` block! You must output the entire ExploitTest.t.sol code wrapped inside a ```solidity ... ``` markdown block. Do not write explanations outside the block."
                    })
                else:
                    # TỐI ƯU: Chỉ đẩy đúng bản code lỗi gần nhất và log lỗi gần nhất lên AI
                    current_messages.append({"role": "assistant", "content": f"```solidity\n{last_generated_code}\n```"})
                    current_messages.append({
                        "role": "user", 
                        "content": f"The 'forge test' failed. Fix the code to pass the test. Error output:\n{latest_error_log}"
                    })
            
            try:
                # Gọi API với mảng tin nhắn đã được gọt sạch rác lịch sử
                response = await client.chat.completions.create(
                    model="llama-3.3-70b-versatile", 
                    messages=current_messages,
                    temperature=0.1
                )
                generated_content = response.choices[0].message.content
                
                # Dùng Regex bóc tách code
                code_match = re.search(r"```solidity(.*?)```", generated_content, re.DOTALL)
                
                if code_match:
                    generated_code = code_match.group(1).strip()
                    last_generated_code = generated_code # Cập nhật bộ nhớ đệm code thành công
                    is_fixing_format = False
                else:
                    await send_log_func("[AGENT-WARNING] Model trả về văn bản giải thích thay vì mã code. Đang ép buộc sinh lại...")
                    last_raw_explanation = generated_content
                    is_fixing_format = True
                    continue # Bỏ qua lượt test này, bắt nó sinh lại ở iteration sau
                
            except Exception as e:
                await send_log_func(f"[SYSTEM-ERROR] Lỗi gọi API Groq: {str(e)}")
                break
                
            # Ghi file test vào phân vùng Sandbox
            sandbox.write_contract("ExploitTest.t.sol", generated_code, is_test=True)
            
            # Chạy kiểm thử
            await send_log_func(f"[FOUNDRY] Chạy lệnh `forge test`...")
            test_result = sandbox.run_tests()
            
            if test_result["success"]:
                await send_log_func(f"\n[FOUNDRY-SUCCESS] ✅ Test chạy thành công! Mã khai thác (PoC) hợp lệ.")
                await send_log_func("[SYSTEM] Đang xuất file PoC hoàn chỉnh.")
                await send_log_func(f"[RESULT_FILE]\n{generated_code}")
                break
            else:
                error_log = test_result["stderr"] if test_result["stderr"] else test_result["stdout"]
                # Cắt ngắn log lỗi (chỉ lấy 500 ký tự đầu) để tiết kiệm token tối đa cho vòng sau
                latest_error_log = error_log[:500] 
                await send_log_func(f"[FOUNDRY-ERROR]\n{latest_error_log}...") 
                await send_log_func(f"[AGENT] Foundry báo lỗi. Đang phân tích log lỗi để tự sửa chữa (Self-healing)...")
                
        if i == MAX_ITERATIONS and not test_result["success"]:
             await send_log_func(f"\n[SYSTEM] ❌ Đã vượt quá số vòng lặp tối đa ({MAX_ITERATIONS}). Không thể tự sửa mã khai thác.")
             
    finally:
        # Giải phóng tài nguyên và xóa thư mục Sandbox tạm thời
        await send_log_func("[SYSTEM] Đang dọn dẹp thư mục tạm...")
        sandbox.cleanup()
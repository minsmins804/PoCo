import asyncio
import os
from openai import AsyncOpenAI
from sandbox import FoundrySandbox

async def run_poco_workflow(contract_code: str, vulnerability_desc: str, send_log_func):
    """
    Hàm điều phối lõi tái hiện lại vòng lặp của paper PoCo.
    Bao gồm: LLM Generation -> Foundry Execution -> Error Parsing -> Self-Healing
    """
    MAX_ITERATIONS = 5
    client = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY", "your-api-key-here"))
    
    await send_log_func("[SYSTEM] Đã nhận yêu cầu. Đang khởi tạo Workspace Foundry tạm thời (Sandbox)...")
    sandbox = FoundrySandbox()
    
    try:
        # Ghi file contract lỗi vào thư mục src/
        sandbox.write_contract("Vulnerable.sol", contract_code, is_test=False)
        
        # 1. Phân tích lỗ hổng
        await send_log_func(f"[AGENT] Đang phân tích lỗ hổng: {vulnerability_desc}")
        
        # Lịch sử hội thoại với Agent
        messages = [
            {"role": "system", "content": "You are an expert Smart Contract auditor. Write a Foundry PoC ExploitTest.t.sol for the provided vulnerable contract."},
            {"role": "user", "content": f"Vulnerability: {vulnerability_desc}\n\nContract:\n```solidity\n{contract_code}\n```\nProvide ONLY the complete Solidity code for the ExploitTest.t.sol."}
        ]
        
        for i in range(1, MAX_ITERATIONS + 1):
            await send_log_func(f"\n--- [ITERATION {i}/{MAX_ITERATIONS}] ---")
            
            # 2. Sinh code bằng OpenAI
            await send_log_func(f"[AGENT] Đang viết mã khai thác bằng LLM...")
            try:
                response = await client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    temperature=0.2
                )
                generated_code = response.choices[0].message.content
                # Xóa format markdown markdown nếu có
                generated_code = generated_code.replace("```solidity\n", "").replace("```", "")
            except Exception as e:
                await send_log_func(f"[SYSTEM-ERROR] Lỗi gọi API OpenAI: {str(e)}")
                break
                
            messages.append({"role": "assistant", "content": generated_code})
            
            # Ghi file test của LLM vào Foundry
            sandbox.write_contract("ExploitTest.t.sol", generated_code, is_test=True)
            
            # 3. Biên dịch và Chạy trong Sandbox
            await send_log_func(f"[FOUNDRY] Chạy lệnh `forge test`...")
            test_result = sandbox.run_tests()
            
            if test_result["success"]:
                await send_log_func(f"\n[FOUNDRY-SUCCESS] ✅ Test chạy thành công! Khai thác hợp lệ.")
                await send_log_func("[SYSTEM] Đang xuất file PoC hoàn chỉnh.")
                await send_log_func(f"[RESULT_FILE]\n{generated_code}")
                break
            else:
                error_log = test_result["stderr"] if test_result["stderr"] else test_result["stdout"]
                await send_log_func(f"[FOUNDRY-ERROR]\n{error_log[:500]}...") # Truncate log dài
                await send_log_func(f"[AGENT] Bắt được lỗi. Đang suy nghĩ cách sửa (Self-healing)...")
                
                # Feedback loop: Đưa lỗi lại cho LLM
                feedback_prompt = f"The 'forge test' failed. Fix the code to pass the test. Error output:\n{error_log}"
                messages.append({"role": "user", "content": feedback_prompt})
                
        if i == MAX_ITERATIONS and not test_result["success"]:
             await send_log_func(f"[SYSTEM] ❌ Đã vượt quá số vòng lặp ({MAX_ITERATIONS}). Không thể sinh PoC.")
             
    finally:
        # 4. Dọn dẹp
        await send_log_func("[SYSTEM] Đang dọn dẹp thư mục tạm...")
        sandbox.cleanup()

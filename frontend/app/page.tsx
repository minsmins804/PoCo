"use client";

import { useState, useEffect, useRef } from "react";

export default function Home() {
  const [contractCode, setContractCode] = useState("");
  const [vulnDesc, setVulnDesc] = useState("");
  const [logs, setLogs] = useState<string[]>([]);
  const [pocCode, setPocCode] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);
  const clientId = useRef(`client_${Math.floor(Math.random() * 10000)}`);
  const ws = useRef<WebSocket | null>(null);
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Kết nối WebSocket khi component mount
    ws.current = new WebSocket(`ws://localhost:8080/ws/logs/${clientId.current}`);
    
    ws.current.onmessage = (event) => {
      const msg = event.data;
      if (msg.startsWith("[RESULT_FILE]")) {
        // Tách file PoC ra khỏi log
        setPocCode(msg.replace("[RESULT_FILE]\n", ""));
        setIsProcessing(false);
      } else {
        setLogs((prev) => [...prev, msg]);
      }
    };

    return () => {
      ws.current?.close();
    };
  }, []);

  // Cuộn log xuống dưới cùng tự động
  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  const handleGenerate = async () => {
    if (!contractCode || !vulnDesc) return alert("Vui lòng nhập đủ mã nguồn và mô tả lỗi.");
    
    setIsProcessing(true);
    setLogs(["[WEB] Bắt đầu gửi yêu cầu tới Backend..."]);
    setPocCode("");

    try {
      const res = await fetch("http://localhost:8080/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          client_id: clientId.current,
          contract_code: contractCode,
          vulnerability_desc: vulnDesc
        })
      });
      const data = await res.json();
      setLogs((prev) => [...prev, `[WEB] Đã kích hoạt Agent: ${data.message}`]);
    } catch (err) {
      setLogs((prev) => [...prev, "[WEB-ERROR] Không thể kết nối tới Backend. Hãy chắc chắn Backend đang chạy tại port 8080."]);
      setIsProcessing(false);
    }
  };

  return (
    <main className="flex h-screen w-full flex-col p-4 gap-4">
      <header className="flex-none pb-2 border-b border-slate-700">
        <h1 className="text-2xl font-bold text-blue-400">PoCo: Agentic Web Exploit Generator</h1>
        <p className="text-sm text-slate-400">Auto-generate Foundry PoCs for Smart Contracts Vulnerabilities</p>
      </header>

      <div className="flex flex-1 gap-4 overflow-hidden">
        {/* Panel 1: Input */}
        <div className="flex flex-col w-1/3 gap-4 border border-slate-700 rounded-lg p-4 bg-slate-900 shadow-xl">
          <h2 className="font-semibold text-lg">1. Input</h2>
          <div className="flex flex-col gap-2 flex-1">
            <label className="text-sm text-slate-300">Vulnerable Smart Contract Code</label>
            <textarea
              className="flex-1 bg-slate-950 border border-slate-700 rounded p-2 text-sm font-mono text-green-400 focus:outline-none focus:border-blue-500"
              placeholder="// Paste Solidity code here..."
              value={contractCode}
              onChange={(e) => setContractCode(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-sm text-slate-300">Vulnerability Annotation</label>
            <input
              type="text"
              className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-sm text-white focus:outline-none focus:border-blue-500"
              placeholder="e.g. Missing access control on mint()"
              value={vulnDesc}
              onChange={(e) => setVulnDesc(e.target.value)}
            />
          </div>
          <button
            onClick={handleGenerate}
            disabled={isProcessing}
            className={`w-full py-3 rounded-lg font-bold transition-all ${isProcessing ? 'bg-slate-600 text-slate-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-500 text-white'}`}
          >
            {isProcessing ? "Agent is working..." : "Generate Exploit (Hack it!)"}
          </button>
        </div>

        {/* Panel 2: Agent Tracking (Real-time Logs) */}
        <div className="flex flex-col w-1/3 border border-slate-700 rounded-lg bg-black shadow-xl overflow-hidden">
          <h2 className="font-semibold text-lg p-4 bg-slate-900 border-b border-slate-700">2. Agent Terminal</h2>
          <div className="flex-1 p-4 overflow-y-auto font-mono text-sm leading-relaxed">
            {logs.map((log, idx) => {
              let colorClasses = "text-slate-300";
              if (log.includes("[ERROR]") || log.includes("FAILED") || log.includes("❌")) colorClasses = "text-red-400";
              if (log.includes("[SUCCESS]") || log.includes("✅")) colorClasses = "text-green-400";
              if (log.includes("[AGENT]")) colorClasses = "text-yellow-300";
              
              return (
                <div key={idx} className={`mb-1 whitespace-pre-wrap ${colorClasses}`}>
                  {log}
                </div>
              );
            })}
            <div ref={logEndRef} />
          </div>
        </div>

        {/* Panel 3: Output PoC */}
        <div className="flex flex-col w-1/3 border border-slate-700 rounded-lg p-4 bg-slate-900 shadow-xl overflow-hidden">
          <h2 className="font-semibold text-lg mb-4">3. Generated PoC Output</h2>
          <div className="flex-1 bg-slate-950 border border-slate-700 rounded p-4 overflow-auto">
            {pocCode ? (
              <pre className="text-sm font-mono text-cyan-400">
                <code>{pocCode}</code>
              </pre>
            ) : (
              <div className="flex h-full items-center justify-center text-slate-500 text-sm">
                Waiting for Agent to generate PoC...
              </div>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}

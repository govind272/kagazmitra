"use client";

import React, { useState } from "react";

type Severity = "HIGH" | "MEDIUM" | "LOW" | "PASS";

interface RuleFinding {
  id: string;
  severity: Severity;
  category: string;
  title: string;
  proof: string;
  recommendation: string;
  rule_reference?: string;
}

interface AuditResponse {
  audit_id: string;
  detected_mode: "documents" | "billing" | "notices";
  verdict: "READY" | "NEEDS_FIX" | "ESCALATE_TO_EXPERT";
  confidence_score: number;
  risk_score: number;
  headline: string;
  summary: string;
  findings: RuleFinding[];
  missing_items: string[];
  action_draft_title: string;
  action_draft: string;
  escalation_reason?: string | null;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export default function KagazMitraDashboard() {
  const [mode, setMode] = useState<string>("auto");
  const [contextNote, setContextNote] = useState<string>("");
  const [files, setFiles] = useState<File[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<AuditResponse | null>(null);
  const [editableDraft, setEditableDraft] = useState<string>("");
  const [copied, setCopied] = useState<boolean>(false);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (files.length === 0) {
      setError("Kam se kam ek document, bill, ya notice upload karein.");
      return;
    }
    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("mode", mode);
      formData.append("context_note", contextNote);
      files.forEach((f) => formData.append("files", f));

      const res = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || "Analysis failed.");
      }

      const data: AuditResponse = await res.json();
      setReport(data);
      setEditableDraft(data.action_draft);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Server se connect nahi ho paya.";
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const loadSample = async (sampleType: "documents" | "billing" | "notices") => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/samples/${sampleType}`);
      const data: AuditResponse = await res.json();
      setReport(data);
      setEditableDraft(data.action_draft);
    } catch {
      setError("Demo sample load nahi ho paya. Backend running check karein.");
    } finally {
      setLoading(false);
    }
  };

  const copyDraft = () => {
    navigator.clipboard.writeText(editableDraft);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const severityStyle = (sev: Severity) => {
    switch (sev) {
      case "HIGH":
        return "border-red-500 bg-red-950/30 text-red-200";
      case "MEDIUM":
        return "border-amber-500 bg-amber-950/30 text-amber-200";
      case "PASS":
        return "border-emerald-500 bg-emerald-950/30 text-emerald-200";
      default:
        return "border-slate-500 bg-slate-800/50 text-slate-200";
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-orange-500 to-amber-600 flex items-center justify-center font-black text-white text-lg shadow-lg">
              KM
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-white">
                KagazMitra{" "}
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-orange-500/20 text-orange-300 ml-1">
                  AI Specialist
                </span>
              </h1>
              <p className="text-xs text-slate-400">Your Personal Paperwork, GST & Legal Compliance Expert</p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400 hidden sm:inline">Instant Demo:</span>
            <button
              type="button"
              onClick={() => loadSample("documents")}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 transition"
            >
              Form & ID Check
            </button>
            <button
              type="button"
              onClick={() => loadSample("billing")}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 transition"
            >
              GST Bill Audit
            </button>
            <button
              type="button"
              onClick={() => loadSample("notices")}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 transition"
            >
              Agreement Trap
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-8 grid grid-cols-1 lg:grid-cols-12 gap-8">
        <section className="lg:col-span-5 space-y-6">
          <form onSubmit={handleAnalyze} className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5">
            <div>
              <h2 className="text-lg font-semibold text-white">1. Upload Kagaz / Document</h2>
              <p className="text-xs text-slate-400 mt-1">
                Aadhaar, Marksheet, GST Bill, Rent Agreement, ya Legal Notice upload karein.
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Specialist Mode
              </label>
              <select
                value={mode}
                onChange={(e) => setMode(e.target.value)}
                className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm focus:outline-none focus:border-orange-500"
              >
                <option value="auto">Auto-Detect Specialist (Recommended)</option>
                <option value="documents">Student & Citizen Docs / Form Verifier</option>
                <option value="billing">MSME & Freelancer GST / Invoice Auditor</option>
                <option value="notices">Agreement, Policy & Legal Notice Decoder</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Files (PDF, JPG, PNG)
              </label>
              <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-700 hover:border-orange-500 rounded-xl p-6 cursor-pointer bg-slate-950/60 transition">
                <span className="text-sm font-medium text-slate-200">
                  {files.length > 0 ? `${files.length} file(s) selected` : "Click to select or drop files here"}
                </span>
                <span className="text-xs text-slate-500 mt-1">Supports multiple pages & cross-document matching</span>
                <input
                  type="file"
                  multiple
                  accept="image/*,.pdf"
                  className="hidden"
                  onChange={(e) => setFiles(Array.from(e.target.files || []))}
                />
              </label>
              {files.length > 0 && (
                <ul className="mt-2 space-y-1 text-xs text-slate-400">
                  {files.map((f, idx) => (
                    <li key={idx} className="truncate">
                      • {f.name} ({(f.size / 1024).toFixed(0)} KB)
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Aapka Goal / Context (Optional)
              </label>
              <textarea
                rows={3}
                value={contextNote}
                onChange={(e) => setContextNote(e.target.value)}
                placeholder="Ex: Scholarship form ke liye docs verify karne hain / Is agreement mein hidden penalties check karo..."
                className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2.5 text-sm focus:outline-none focus:border-orange-500"
              />
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-red-950/60 border border-red-700 text-xs text-red-200">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-orange-500 to-amber-600 hover:from-orange-600 hover:to-amber-700 font-semibold text-sm text-white shadow-lg disabled:opacity-50 transition"
            >
              {loading ? "Running Specialist Audit..." : "Run Specialist Audit"}
            </button>
          </form>
        </section>

        <section className="lg:col-span-7">
          {!report ? (
            <div className="h-full min-h-[420px] bg-slate-900/50 border border-slate-800 rounded-2xl p-8 flex flex-col items-center justify-center text-center">
              <div className="w-14 h-14 rounded-2xl bg-slate-800 flex items-center justify-center text-orange-400 font-bold text-xl mb-4">
                AI
              </div>
              <h3 className="text-lg font-semibold text-white">Ready to Inspect Your Documents</h3>
              <p className="text-sm text-slate-400 max-w-md mt-2">
                Left side se apne documents upload karein ya upar diye gaye{" "}
                <strong className="text-slate-200">Instant Demo</strong> buttons par click karke live specialist report dekhein.
              </p>
            </div>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-6 print:bg-white print:text-black">
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-800 pb-5">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-800 text-slate-300">
                      ID: {report.audit_id}
                    </span>
                    <span className="text-xs font-bold uppercase px-2.5 py-1 rounded bg-orange-500/20 text-orange-300">
                      {report.detected_mode}
                    </span>
                    <span
                      className={`text-xs font-bold px-2.5 py-1 rounded ${
                        report.verdict === "READY"
                          ? "bg-emerald-500/20 text-emerald-300"
                          : report.verdict === "NEEDS_FIX"
                          ? "bg-red-500/20 text-red-300"
                          : "bg-amber-500/20 text-amber-300"
                      }`}
                    >
                      {report.verdict.replace(/_/g, " ")}
                    </span>
                  </div>
                  <h2 className="text-xl font-bold text-white mt-3">{report.headline}</h2>
                  <p className="text-sm text-slate-300 mt-1.5 leading-relaxed">{report.summary}</p>
                </div>

                <div className="flex gap-3">
                  <div className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-center">
                    <div className="text-xs text-slate-400">Risk Score</div>
                    <div className={`text-lg font-bold ${report.risk_score > 50 ? "text-red-400" : "text-emerald-400"}`}>
                      {report.risk_score}/100
                    </div>
                  </div>
                  <div className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-center">
                    <div className="text-xs text-slate-400">AI Confidence</div>
                    <div className="text-lg font-bold text-sky-400">{report.confidence_score}%</div>
                  </div>
                </div>
              </div>

              <div className="space-y-3">
                <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
                  Verification Findings & Citations ({report.findings.length})
                </h3>
                {report.findings.map((item) => (
                  <div key={item.id} className={`border-l-4 rounded-xl p-4 space-y-1.5 ${severityStyle(item.severity)}`}>
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-sm">
                        [{item.severity}] {item.title}
                      </span>
                      {item.rule_reference && (
                        <span className="text-[11px] font-mono opacity-80 bg-black/30 px-2 py-0.5 rounded">
                          {item.rule_reference}
                        </span>
                      )}
                    </div>
                    <p className="text-xs opacity-95">
                      <strong>Evidence:</strong> {item.proof}
                    </p>
                    <p className="text-xs opacity-90">
                      <strong>Specialist Fix:</strong> {item.recommendation}
                    </p>
                  </div>
                ))}
              </div>

              {report.missing_items.length > 0 && (
                <div className="bg-slate-950 border border-slate-800 rounded-xl p-4">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-400 mb-2">
                    Missing Documents / Action Items
                  </h4>
                  <ul className="space-y-1 text-sm text-slate-300">
                    {report.missing_items.map((m, i) => (
                      <li key={i}>☐ {m}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-semibold text-white">{report.action_draft_title}</h4>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={copyDraft}
                      className="text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 transition"
                    >
                      {copied ? "Copied!" : "Copy Draft"}
                    </button>
                    <button
                      type="button"
                      onClick={() => window.print()}
                      className="text-xs px-3 py-1.5 rounded-lg bg-orange-600 hover:bg-orange-500 text-white font-medium transition"
                    >
                      Export / Print PDF
                    </button>
                  </div>
                </div>
                <textarea
                  rows={6}
                  value={editableDraft}
                  onChange={(e) => setEditableDraft(e.target.value)}
                  className="w-full rounded-xl bg-slate-950 border border-slate-800 p-3.5 text-xs font-mono text-slate-200 focus:outline-none focus:border-orange-500"
                />
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

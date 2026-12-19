"use client";

import { useState } from "react";
import Modal from "./Modal";
import { uploadReport } from "@/lib/api";

export default function UploadModal({
  apiKey,
  onClose,
  onUploaded,
}: {
  apiKey: string;
  onClose: () => void;
  onUploaded: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  async function submit() {
    if (!file) return;
    setBusy(true);
    setMessage(null);
    try {
      const r = await uploadReport(apiKey, file);
      setMessage({
        ok: true,
        text: `Imported ${r.upserted} closed positions${r.skipped_rows ? ` (${r.skipped_rows} rows skipped)` : ""}. Re-uploading the same report never creates duplicates.`,
      });
      onUploaded();
    } catch (e) {
      setMessage({ ok: false, text: e instanceof Error ? e.message : "Upload failed" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal title="Upload MT5 report" onClose={onClose}>
      <p className="text-sm text-ink-300">
        In MT5 open the History tab, choose a date range, right-click → Report → HTML (or CSV), then pick that file here.
        Use this when your PC sync agent is not running.
      </p>
      <input
        type="file"
        accept=".html,.htm,.csv,text/html,text/csv"
        className="field mt-4"
        aria-label="MT5 report file"
        onChange={(e) => {
          setFile(e.target.files?.[0] ?? null);
          setMessage(null);
        }}
      />
      {message ? (
        <p role={message.ok ? "status" : "alert"} className={`mt-3 text-sm ${message.ok ? "text-gain" : "text-loss"}`}>
          {message.text}
        </p>
      ) : null}
      <div className="mt-5 flex justify-end gap-2">
        <button className="btn" onClick={onClose}>
          Close
        </button>
        <button className="btn btn-primary" onClick={submit} disabled={!file || busy}>
          {busy ? "Uploading…" : "Upload report"}
        </button>
      </div>
    </Modal>
  );
}

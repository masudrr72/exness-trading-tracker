"use client";

import { useState } from "react";

export default function ApiKeyGate({ onSave }: { onSave: (key: string) => void }) {
  const [value, setValue] = useState("");

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-5">
      <div className="panel p-6">
        <h1 className="text-xl font-semibold">Exness Discipline Tracker</h1>
        <p className="mt-2 text-sm text-ink-300">
          Enter the API key you set on the backend. It is stored only in this browser.
        </p>
        <form
          className="mt-5 space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (value.trim()) onSave(value.trim());
          }}
        >
          <label className="block text-sm text-ink-300" htmlFor="api-key">
            API key
          </label>
          <input
            id="api-key"
            type="password"
            autoComplete="off"
            className="field"
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
          <button type="submit" className="btn btn-primary w-full" disabled={!value.trim()}>
            Open dashboard
          </button>
        </form>
      </div>
    </main>
  );
}

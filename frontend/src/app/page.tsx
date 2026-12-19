"use client";

import { useCallback, useEffect, useState } from "react";
import ApiKeyGate from "@/components/ApiKeyGate";
import Dashboard from "@/components/Dashboard";

const STORAGE_KEY = "dt_api_key";

export default function Page() {
  // undefined = still reading localStorage, null = no key saved
  const [apiKey, setApiKey] = useState<string | null | undefined>(undefined);

  useEffect(() => {
    setApiKey(window.localStorage.getItem(STORAGE_KEY));
  }, []);

  const save = useCallback((key: string) => {
    window.localStorage.setItem(STORAGE_KEY, key);
    setApiKey(key);
  }, []);

  const logout = useCallback(() => {
    window.localStorage.removeItem(STORAGE_KEY);
    setApiKey(null);
  }, []);

  if (apiKey === undefined) return null;
  if (!apiKey) return <ApiKeyGate onSave={save} />;
  return <Dashboard apiKey={apiKey} onLogout={logout} />;
}

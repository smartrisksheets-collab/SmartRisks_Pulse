// src/components/settings/OwnerLoopSettings.tsx

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuthStore } from "../../store/authStore";
import { getOwnerLoopSettings, patchOwnerLoopSettings } from "../../services/ownerLoop";
import type { OwnerLoopSettings as Settings, OwnerLoopTrigger } from "../../types/ownerLoop";

const QUERY_KEY = ["owner-loop-settings"];

function TriggerGroup({ title, triggers, saving, onToggle }: {
  title: string;
  triggers: OwnerLoopTrigger[];
  saving: string | null;
  onToggle: (key: string, enabled: boolean) => void;
}) {
  return (
    <div className="tax-card">
      <div className="tax-card-hd">
        <span className="tax-card-hd-title">{title}</span>
        <span className="tiny muted">{triggers.filter((t) => t.enabled).length} of {triggers.length} on</span>
      </div>
      <div className="tax-card-bd">
        {triggers.map((t) => (
          <div key={t.key} className="cat-map-row">
            <label className="cat-map-name" htmlFor={`ol-${t.key}`}>{t.label}</label>
            <div style={{ display: "flex", alignItems: "flex-start", gap: 10 }}>
              <input
                type="checkbox"
                id={`ol-${t.key}`}
                checked={t.enabled}
                disabled={saving === t.key}
                onChange={(e) => onToggle(t.key, e.target.checked)}
                style={{ width: 18, height: 18, marginTop: 4 }}
              />
              <span className="muted small">{t.description}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function OwnerLoopSettings() {
  const queryClient = useQueryClient();
  const hasIncident = useAuthStore((s) => (s.claims?.modules ?? []).includes("incident"));
  const query = useQuery<Settings>({ queryKey: QUERY_KEY, queryFn: getOwnerLoopSettings });
  const [saving, setSaving] = useState<string | null>(null);
  const [msg, setMsg] = useState("");

  const mutation = useMutation({
    mutationFn: (vars: { key: string; enabled: boolean }) =>
      patchOwnerLoopSettings({ triggers: { [vars.key]: vars.enabled } }),
    onMutate: (vars) => { setSaving(vars.key); setMsg(""); },
    onSuccess: (data) => { queryClient.setQueryData(QUERY_KEY, data); setMsg("Owner follow-up saved."); },
    onError: () => setMsg("Save failed. Please try again."),
    onSettled: () => setSaving(null),
  });

  if (query.isLoading) return <p className="muted small">Loading owner follow-up…</p>;
  if (!query.data) return <p style={{ color: "#ef4444", fontSize: 13 }}>Failed to load owner follow-up settings.</p>;

  const risks = query.data.triggers.filter((t) => t.record_type === "risk");
  const incidents = query.data.triggers.filter((t) => t.record_type === "incident");
  const onToggle = (key: string, enabled: boolean) => mutation.mutate({ key, enabled });

  return (
    <div className="settings-section">
      <div className="settings-title">Owner Follow-up</div>
      <p className="muted small">
        When one of these happens, Pulse emails the owner a link to respond. Owner emails are set in
        Taxonomy, under Dept/Risk Owner. Each change is saved at once.
      </p>
      <div style={{ marginTop: 16, display: "grid", gap: 14 }}>
        <TriggerGroup title="Risk Register" triggers={risks} saving={saving} onToggle={onToggle} />
        {hasIncident && (
          <TriggerGroup title="Incident Log" triggers={incidents} saving={saving} onToggle={onToggle} />
        )}
      </div>
      {msg && (
        <p style={{ fontSize: 13, color: msg.includes("saved") ? "#01b88e" : "#ef4444", marginTop: 10 }}>
          {msg}
        </p>
      )}
    </div>
  );
}

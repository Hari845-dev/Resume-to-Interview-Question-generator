"use client";

import { useEffect, useState } from "react";
import { api, SystemStatus } from "@/lib/api";

export default function SystemStatusPanel() {
  const [status, setStatus] = useState<SystemStatus | null>(null);

  useEffect(() => {
    api.status().then(setStatus).catch(() => setStatus(null));
  }, []);

  if (!status) return null;

  return (
    <div className="card" style={{ padding: "16px 20px", marginBottom: 20 }}>
      <strong style={{ fontSize: 13, letterSpacing: "0.05em" }}>SYSTEM STATUS</strong>
      <div className="grid-3" style={{ marginTop: 12 }}>
        <div>
          <span className={`status-dot ${status.mongodb_connected ? "on" : "off"}`} />
          MongoDB {status.mongodb_connected ? "Connected" : "Disconnected"}
        </div>
        <div>
          <span className={`status-dot ${status.gemini_available ? "on" : "off"}`} />
          Gemini {status.gemini_available ? "Available" : "Not Configured"}
        </div>
        <div>
          <span className={`status-dot ${status.resume_cache_active ? "on" : "off"}`} />
          Resume Cache {status.resume_cache_active ? "Active" : "Inactive"}
        </div>
        <div>
          <span className={`status-dot ${status.skill_cache_active ? "on" : "off"}`} />
          Skill Cache {status.skill_cache_active ? "Active" : "Inactive"}
        </div>
        <div>
          <span className={`status-dot ${status.aptitude_bank_count > 0 ? "on" : "off"}`} />
          Aptitude Bank {status.aptitude_bank_count} Questions
        </div>
      </div>
    </div>
  );
}

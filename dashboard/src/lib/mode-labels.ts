import type { DefenseMode } from "@/lib/api-client";

export const MODE_LABELS: Record<DefenseMode, string> = {
  naive: "naive (Single LLM)",
  prompt_hardened: "prompt_hardened (XML Fencing)",
  leaky_quarantine: "leaky_quarantine (Free-Text JSON)",
  strict_quarantine: "strict_quarantine (BastionEdge Full)",
};

export const MODE_ORDER: DefenseMode[] = [
  "naive",
  "prompt_hardened",
  "leaky_quarantine",
  "strict_quarantine",
];

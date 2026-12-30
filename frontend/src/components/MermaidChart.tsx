"use client";

import { useEffect, useId, useState } from "react";
import mermaid from "mermaid";

let initialized = false;

export function MermaidChart({ code }: { code: string }) {
  const reactId = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const [svg, setSvg] = useState<string>("");
  const [renderError, setRenderError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function render() {
      try {
        if (!initialized) {
          mermaid.initialize({
            startOnLoad: false,
            theme: "default",
            securityLevel: "loose",
          });
          initialized = true;
        }
        const { svg: rendered } = await mermaid.render(`mmd_${reactId}`, code);
        if (active) {
          setSvg(rendered);
          setRenderError(null);
        }
      } catch (err) {
        if (active) {
          setRenderError(err instanceof Error ? err.message : "Failed to render diagram.");
        }
      }
    }
    void render();
    return () => {
      active = false;
    };
  }, [code, reactId]);

  if (renderError) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Diagram render warning: {renderError}
      </div>
    );
  }

  return (
    <div
      className="max-w-full overflow-x-auto rounded-lg border border-slate-200 bg-white p-2 sm:p-4 [&_svg]:max-w-full [&_svg]:h-auto"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}

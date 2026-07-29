"use client";

import { ExternalLink, FileCheck2, X } from "lucide-react";
import { useEffect, useState } from "react";

import type { EvidenceView } from "@/data/demo";

export function EvidenceInspector({ items }: { items: EvidenceView[] }) {
  const [selected, setSelected] = useState<EvidenceView | null>(null);

  useEffect(() => {
    if (!selected) return;
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSelected(null);
    };
    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [selected]);

  return (
    <>
      <section className="evidence-list" aria-labelledby="evidence-heading">
        <div className="section-heading">
          <div>
            <span className="eyebrow">PROVENANCE</span>
            <h2 id="evidence-heading">证据索引</h2>
          </div>
          <span className="count-mark">{items.length}</span>
        </div>
        {items.map((item) => (
          <button
            className="evidence-row"
            key={item.id}
            onClick={() => setSelected(item)}
            aria-label={`查看证据 ${item.id}`}
          >
            <span className={`tier tier-${item.tier.toLowerCase()}`}>{item.tier}</span>
            <span>
              <strong>{item.title}</strong>
              <small>
                {item.source} · {item.publishedAt.slice(0, 10)}
              </small>
            </span>
          </button>
        ))}
      </section>

      {selected ? (
        <div className="drawer-backdrop" onMouseDown={() => setSelected(null)}>
          <aside
            className="evidence-drawer"
            role="dialog"
            aria-modal="true"
            aria-label="证据检查器"
            onMouseDown={(event) => event.stopPropagation()}
          >
            <header>
              <div>
                <span className="eyebrow">EVIDENCE {selected.id}</span>
                <h2>{selected.title}</h2>
              </div>
              <button
                className="icon-button"
                onClick={() => setSelected(null)}
                aria-label="关闭证据检查器"
              >
                <X size={19} />
              </button>
            </header>
            <dl className="evidence-meta">
              <div>
                <dt>来源</dt>
                <dd>{selected.source}</dd>
              </div>
              <div>
                <dt>等级</dt>
                <dd>
                  {selected.tier} · {selected.tierLabel}
                </dd>
              </div>
              <div>
                <dt>披露时间</dt>
                <dd>{selected.publishedAt}</dd>
              </div>
              <div>
                <dt>可用时间</dt>
                <dd>{selected.availableAsOf}</dd>
              </div>
              <div>
                <dt>声明类型</dt>
                <dd className="mono">{selected.claimType}</dd>
              </div>
            </dl>
            <section className="drawer-excerpt">
              <FileCheck2 size={19} aria-hidden="true" />
              <p>{selected.excerpt}</p>
            </section>
            <a
              className="source-link"
              href={selected.url}
              target="_blank"
              rel="noreferrer"
            >
              查看原始来源
              <ExternalLink size={15} />
            </a>
          </aside>
        </div>
      ) : null}
    </>
  );
}

"use client";

import {
  Bot,
  BriefcaseBusiness,
  ChartNoAxesCombined,
  CircleGauge,
  Database,
  FileSearch,
  Newspaper,
  ScrollText,
} from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

const primaryItems = [
  { href: "/", label: "每周概览", icon: CircleGauge },
  { href: "/portfolio", label: "持仓", icon: BriefcaseBusiness },
  { href: "/intelligence", label: "每日情报", icon: Newspaper },
  { href: "/research", label: "证券研究", icon: FileSearch },
  { href: "/decisions", label: "决策复盘", icon: ScrollText },
  { href: "/agents", label: "Agent Registry", icon: Bot },
  { href: "/settings/sources", label: "数据源", icon: Database },
];

const mobileItems = primaryItems.slice(0, 5);

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="app-frame">
      <aside className="side-rail">
        <Link className="wordmark" href="/" aria-label="WealthPilot 首页">
          <span className="wordmark-mark">
            <ChartNoAxesCombined size={18} strokeWidth={1.8} />
          </span>
          <span>
            <strong>WealthPilot</strong>
            <small>私人投资研究台</small>
          </span>
        </Link>
        <nav className="side-nav" aria-label="主导航">
          {primaryItems.map(({ href, label, icon: Icon }, index) => (
            <Link href={href} key={href} className={index === 0 ? "nav-active" : ""}>
              <Icon size={17} strokeWidth={1.7} aria-hidden="true" />
              <span>{label}</span>
            </Link>
          ))}
        </nav>
        <div className="rail-footer">
          <span className="live-dot" aria-hidden="true" />
          <span>
            Demo 隔离环境
            <small>最后同步 07:24</small>
          </span>
        </div>
      </aside>
      <main className="workspace">{children}</main>
      <nav className="mobile-nav" aria-label="移动导航">
        {mobileItems.map(({ href, label, icon: Icon }) => (
          <Link href={href} key={href}>
            <Icon size={19} strokeWidth={1.7} aria-hidden="true" />
            <span>{label}</span>
          </Link>
        ))}
        <Link href="/agents">
          <Bot size={19} strokeWidth={1.7} aria-hidden="true" />
          <span>Agent Registry</span>
        </Link>
      </nav>
    </div>
  );
}

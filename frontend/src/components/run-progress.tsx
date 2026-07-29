import { Check, LoaderCircle } from "lucide-react";

const stages = ["采集", "研究", "多空辩论", "风险委员会", "CIO 汇总"];

export function RunProgress({ current = 4 }: { current?: number }) {
  return (
    <ol className="run-progress" aria-label="研究运行阶段">
      {stages.map((stage, index) => {
        const done = index < current;
        const active = index === current;
        return (
          <li key={stage} className={active ? "stage-active" : done ? "stage-done" : ""}>
            <span>
              {done ? (
                <Check size={13} strokeWidth={2.4} aria-hidden="true" />
              ) : active ? (
                <LoaderCircle size={13} aria-hidden="true" />
              ) : (
                index + 1
              )}
            </span>
            {stage}
          </li>
        );
      })}
    </ol>
  );
}

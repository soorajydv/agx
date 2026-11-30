"use client";

import {
  CalendarDays,
  CircleDollarSign,
  Fuel,
  Gauge,
  MapPin,
  ShieldCheck,
  Zap,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type VehicleResult = {
  title: string;
  summary?: string;
  fields: Record<string, string>;
  source?: string;
  retrievedAt?: string;
};

const fieldIcons: Record<string, typeof Fuel> = {
  fuel: Fuel,
  body: Zap,
  transmission: Gauge,
  mileage: Gauge,
  price: CircleDollarSign,
  location: MapPin,
  status: ShieldCheck,
};

function parseResponse(text: string): { intro?: string; results: VehicleResult[]; disclaimer?: string } {
  const clean = text.replace(/\r/g, "");
  const blocks = clean.split(/\n\s*-{3,}\s*\n/);
  const results: VehicleResult[] = [];
  let intro: string | undefined;
  let disclaimer: string | undefined;

  for (const block of blocks) {
    const lines = block.split("\n").map((line) => line.trim()).filter(Boolean);
    const titleIndex = lines.findIndex((line) => /^\d{4}\s+/.test(line));
    const disclaimerLine = lines.find((line) => /data is current as of/i.test(line));
    if (disclaimerLine) {
      disclaimer = disclaimerLine.replace(/^[*_]+|[*_]+$/g, "");
    }
    if (titleIndex < 0) {
      const textLines = lines.filter(
        (line) => !/^(AI|Powered by RAG|AI Online|Sources?:)/i.test(line) && !/data is current as of/i.test(line)
      );
      if (textLines.length && !intro) intro = textLines.join(" ");
      continue;
    }

    const title = lines[titleIndex];
    const fields: Record<string, string> = {};
    const tableStart = lines.findIndex((line, index) => index > titleIndex && /^\|\s*Field\s*\|/i.test(line));
    const summaryLines = lines.slice(titleIndex + 1, tableStart >= 0 ? tableStart : lines.length).filter(
      (line) => !/^(Sources?:|data is current as of)/i.test(line)
    );

    for (const line of lines.slice(tableStart >= 0 ? tableStart + 1 : lines.length)) {
      const match = line.match(/^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|$/);
      if (!match || /^[-: ]+$/.test(match[1]) || /^[-: ]+$/.test(match[2])) continue;
      fields[match[1].trim().toLowerCase()] = match[2].trim();
    }

    const sourceLine = lines.find((line) => /^Sources?:/i.test(line));
    const sourceMatch = sourceLine?.match(/^Sources?:\s*(.*?)(?:,\s*retrieved\s+(.+))?$/i);
    results.push({
      title,
      summary: summaryLines.join(" ") || undefined,
      fields,
      source: sourceMatch?.[1],
      retrievedAt: sourceMatch?.[2],
    });
  }

  return { intro, results, disclaimer };
}

function prettyField(label: string, value: string) {
  return (
    <div key={label} className="flex min-w-0 items-center gap-2 rounded-lg bg-slate-50 px-3 py-2">
      {(() => {
        const Icon = fieldIcons[label] || CalendarDays;
        return <Icon className="h-3.5 w-3.5 shrink-0 text-blue-600" />;
      })()}
      <div className="min-w-0">
        <p className="text-[10px] font-medium uppercase tracking-wide text-slate-400">{label}</p>
        <p className="truncate text-xs font-semibold text-slate-700">{value}</p>
      </div>
    </div>
  );
}

function MarkdownBody({ text, compact = false }: { text: string; compact?: boolean }) {
  return (
    <div className={compact ? "space-y-1 text-xs leading-5 text-slate-600" : "space-y-3 text-sm leading-6 text-slate-700"}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: ({ children }) => <p className="m-0 whitespace-pre-wrap">{children}</p>,
          h1: ({ children }) => <h1 className="text-xl font-bold tracking-tight text-slate-950">{children}</h1>,
          h2: ({ children }) => <h2 className="text-base font-bold tracking-tight text-slate-950">{children}</h2>,
          h3: ({ children }) => <h3 className="text-sm font-bold text-slate-900">{children}</h3>,
          ul: ({ children }) => <ul className="list-disc space-y-1 pl-5">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal space-y-1 pl-5">{children}</ol>,
          li: ({ children }) => <li className="pl-1">{children}</li>,
          strong: ({ children }) => <strong className="font-semibold text-slate-950">{children}</strong>,
          em: ({ children }) => <em className="text-slate-600">{children}</em>,
          blockquote: ({ children }) => (
            <blockquote className="border-l-2 border-blue-300 pl-3 italic text-slate-600">{children}</blockquote>
          ),
          a: ({ children, href }) => (
            <a href={href} className="font-medium text-blue-700 underline decoration-blue-200 underline-offset-2 hover:text-blue-800">
              {children}
            </a>
          ),
          hr: () => <hr className="border-slate-200" />,
          table: ({ children }) => (
            <div className="my-2 overflow-x-auto rounded-lg border border-slate-200">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">{children}</table>
            </div>
          ),
          thead: ({ children }) => <thead className="bg-slate-50">{children}</thead>,
          th: ({ children }) => <th className="whitespace-nowrap px-3 py-2 font-semibold text-slate-700">{children}</th>,
          td: ({ children }) => <td className="border-t border-slate-100 px-3 py-2 text-slate-600">{children}</td>,
          code: ({ children }) => (
            <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[0.85em] text-slate-800">{children}</code>
          ),
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}

function PlainResponse({ text }: { text: string }) {
  return <MarkdownBody text={text} />;
}

export function AIResponse({ text }: { text: string }) {
  const parsed = parseResponse(text);
  if (!parsed.results.length) return <PlainResponse text={text} />;

  return (
    <div className="space-y-3">
      {parsed.intro && (
        <MarkdownBody text={parsed.intro} />
      )}
      <div className="space-y-3">
        {parsed.results.map((result, index) => (
          <article key={`${result.title}-${index}`} className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-4 py-3">
              <div>
                <p className="text-sm font-bold text-slate-900">{result.title}</p>
                {result.summary && (
                  <div className="mt-1"><MarkdownBody text={result.summary} compact /></div>
                )}
              </div>
              {index === 0 && <span className="shrink-0 rounded-full bg-blue-50 px-2 py-1 text-[10px] font-semibold text-blue-700">Top match</span>}
            </div>
            <div className="grid grid-cols-2 gap-2 px-4 py-3 sm:grid-cols-3">
              {Object.entries(result.fields).map(([label, value]) => prettyField(label, value))}
            </div>
            {(result.source || result.retrievedAt) && (
              <div className="flex items-center gap-1.5 border-t border-slate-100 px-4 py-2 text-[10px] text-slate-400">
                <ShieldCheck className="h-3 w-3" />
                <span>RAG source record</span>
                {result.retrievedAt && <span>· {result.retrievedAt}</span>}
              </div>
            )}
          </article>
        ))}
      </div>
      {parsed.disclaimer && <p className="pt-1 text-[11px] leading-relaxed text-slate-400">{parsed.disclaimer}</p>}
    </div>
  );
}

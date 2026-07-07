#!/usr/bin/env node

/**
 * Download script for meta-llama/Llama-3.1-8B-Instruct
 *
 * Requirements:
 *   npm install @huggingface/hub
 *
 * Usage:
 *   HF_TOKEN=your_token node download_llama.js
 *   node download_llama.js --token your_token --output ./models
 */

import { listFiles } from "@huggingface/hub";
import { createWriteStream, mkdirSync, existsSync, statSync } from "fs";
import { join, dirname } from "path";
import { pipeline } from "stream/promises";
import { Readable } from "stream";
import { parseArgs } from "util";

// ── CLI args ────────────────────────────────────────────────────────────────
const { values } = parseArgs({
  options: {
    token:  { type: "string",  short: "t" },
    output: { type: "string",  short: "o", default: "./Llama-3.1-8B-Instruct" },
    help:   { type: "boolean", short: "h", default: false },
  },
  strict: false,
});

if (values.help) {
  console.log(`
Usage: node download_llama.js [options]

Options:
  -t, --token   HuggingFace access token (or set HF_TOKEN env var)
  -o, --output  Local directory to save the model  [default: ./Llama-3.1-8B-Instruct]
  -h, --help    Show this help message

Note: You must have been granted access to meta-llama/Llama-3.1-8B-Instruct
      on huggingface.co before downloading.
`);
  process.exit(0);
}

const HF_TOKEN   =process.env.HF_TOKEN || values.token;
const OUTPUT_DIR = values.output;
const REPO_ID    = "meta-llama/Llama-3.1-8B-Instruct";
const REPO_TYPE  = "model";

if (!HF_TOKEN) {
  console.error("❌  No HuggingFace token found.\n" +
    "    Set the HF_TOKEN environment variable or pass --token <your_token>.");
  process.exit(1);
}

// ── Helpers ─────────────────────────────────────────────────────────────────

function formatBytes(bytes) {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${(bytes / k ** i).toFixed(2)} ${sizes[i]}`;
}

function ensureDir(filePath) {
  const dir = dirname(filePath);
  if (!existsSync(dir)) mkdirSync(dir, { recursive: true });
}

/**
 * Download a single file via direct fetch with Authorization header.
 * Follows HF's CDN redirect (the token is sent on the initial request only).
 */
async function downloadFileWithProgress(filePath, fileSize, destPath) {
  // Skip if already fully downloaded
  if (existsSync(destPath)) {
    const localSize = statSync(destPath).size;
    if (fileSize && localSize === fileSize) {
      console.log(`  ⏭  Skipping (already exists): ${filePath}`);
      return;
    }
  }

  ensureDir(destPath);

  const url = `https://huggingface.co/${REPO_ID}/resolve/main/${filePath}`;

  const response = await fetch(url, {
    headers: { Authorization: `Bearer ${HF_TOKEN}` },
    redirect: "follow",   // follow the CDN redirect automatically
  });

  if (!response.ok) {
    throw new Error(
      `HTTP ${response.status} downloading ${filePath}\n` +
      `  URL: ${url}\n` +
      `  Hint: ${response.status === 403
        ? "Access denied — make sure you accepted the model license at huggingface.co/meta-llama/Llama-3.1-8B-Instruct"
        : response.statusText}`
    );
  }

  const total    = fileSize ?? 0;
  let downloaded = 0;
  let lastPct    = -1;

  // Wrap the web ReadableStream so we can track progress
  async function* withProgress(webStream) {
    for await (const chunk of webStream) {
      downloaded += chunk.length;
      if (total > 0) {
        const pct = Math.floor((downloaded / total) * 100);
        if (pct !== lastPct) {
          process.stdout.write(
            `\r  ⬇  ${filePath}  ${formatBytes(downloaded)} / ${formatBytes(total)}  (${pct}%)`
          );
          lastPct = pct;
        }
      } else {
        process.stdout.write(`\r  ⬇  ${filePath}  ${formatBytes(downloaded)}`);
      }
      yield chunk;
    }
  }

  await pipeline(
    Readable.from(withProgress(response.body)),
    createWriteStream(destPath)
  );

  console.log(`\n  ✅  Saved: ${destPath}`);
}

// ── Main ─────────────────────────────────────────────────────────────────────

async function main() {
  console.log(`\n🦙  Downloading ${REPO_ID}`);
  console.log(`📁  Output directory: ${OUTPUT_DIR}\n`);

  const credentials = { accessToken: HF_TOKEN };

  // List all files in the repo
  const files = [];
  for await (const fileInfo of listFiles({
    repo:        { type: REPO_TYPE, name: REPO_ID },
    credentials,
    recursive:   true,
  })) {
    if (fileInfo.type === "file") files.push(fileInfo);
  }

  if (files.length === 0) {
    console.error("❌  No files found. Check that your token has access to this repo.");
    process.exit(1);
  }

  const totalSize = files.reduce((sum, f) => sum + (f.size ?? 0), 0);
  console.log(`Found ${files.length} files  (${formatBytes(totalSize)} total)\n`);

  for (let i = 0; i < files.length; i++) {
    const file     = files[i];
    const destPath = join(OUTPUT_DIR, file.path);
    console.log(`[${i + 1}/${files.length}] ${file.path}  (${formatBytes(file.size ?? 0)})`);
    await downloadFileWithProgress(file.path, file.size, destPath);
  }

  console.log(`\n🎉  All files downloaded to: ${OUTPUT_DIR}`);
}

main().catch((err) => {
  console.error("\n❌  Error:", err.message);
  process.exit(1);
});
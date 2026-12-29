#!/usr/bin/env python3
"""Deterministic sheet renderer for VPS post ideation v2 (Slice 4).

Usage:
  python3 state/sheet_renderer.py render SPEC.json --out OUTPUT.png
      [--html-out OUTPUT.html] [--meta-out META.json]
  python3 state/sheet_renderer.py --selfcheck

Stdlib only. Live rendering uses /usr/bin/google-chrome in headless mode.
No Chrome invocation or network access happens during import or --selfcheck.
"""
from __future__ import annotations

import argparse
import base64
import fcntl
import hashlib
import html
import json
import math
import os
import re
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

CHROME = "/usr/bin/google-chrome"
CHROME_TIMEOUT_S = 30
MIN_SHEET_HEIGHT = 300
MAX_SHEET_HEIGHT = 6000
MIN_IMAGE_SIDE = 600
EXPECTED_PNG_WIDTH = 2120
MAX_PNG_DIMENSION = 20000
MAX_PNG_RAW_BYTES = 96 * 1024 * 1024
PNG_INFLATE_SLICE = 64 * 1024

ROOT = Path(__file__).resolve().parent.parent
NOTES_DIR = ROOT / "notes"
STATE_DIR = ROOT / "state"
DESIGN_SPEC_PATH = ROOT / "rules" / "images" / "sheet-design-spec.md"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MEASURE_MARKER = "<!--sheet-renderer-measure-->"

CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
MEASURE_EVENT_HANDLER_RE = re.compile(r"(?i)(?<=[\s/])on[a-z]+\s*=")
MEASURE_SCRIPT_URI_RE = re.compile(r"(?i)\b(?:javascript|data)\s*:")
MEASURE_EXTERNAL_RESOURCE_RE = re.compile(
    r"(?i)(?:\b(?:src|href)\s*=\s*[\"']?\s*(?:https?:)?//)"
    r"|(?:\burl\(\s*[\"']?\s*(?:https?:)?//)"
)
DASH_RE = re.compile(r"[\u2013\u2014]")
HASHTAG_RE = re.compile(r"(?:^|[\s(])#[A-Za-z0-9_]+")
URL_STRIP_RE = re.compile(r"(?:https?://|www\.|github\.com/)\S+", re.I)
PRIVATE_GOAL_RE = re.compile(
    r"(?i)(?:\b(?:followers?|subscribers?|revenue|mrr|arr|installs?|downloads?|sales)\b[^.\n]{0,40}\b(?:goal|target|milestone)\b"
    r"|\b(?:goal|target|milestone)\b[^.\n]{0,40}\b(?:followers?|subscribers?|revenue|mrr|arr|installs?|downloads?)\b"
    r"|\b(?:hit|reach|grow\s+to|get\s+to)\s+\d[\d,.]*\s*[km]?\+?\s*(?:followers?|subscribers?|revenue|mrr|arr|installs?|downloads?)\b"
    r"|\b(?:private\s+)?goals?\s*:)"
)
# Same pattern as rules/images/lint-images.py SOURCE.
SOURCE_LINT_RE = re.compile(
    r"https?://|github\.com/|\bparam\.rs\b|\bcommit\b|\b[0-9a-f]{7,40}\b|\.rs\b|\.md\b|\bxai-org\b",
    re.I,
)
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
SOURCE_URL_RE = re.compile(
    r"https?://[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?::\d+)?(?:/\S*)?", re.I
)
SOURCE_GITHUB_RE = re.compile(
    r"\bgithub\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", re.I
)
SOURCE_FILE_RE = re.compile(
    r"(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_-]+\.(?:rs|md)\b", re.I
)
SOURCE_COMMIT_RE = re.compile(r"\b[0-9a-f]{7,40}\b", re.I)

OFFICIAL_SHAPES = {
    "circle",
    "squircle",
    "rounded_square",
    "wide_rect",
    "plump_blob",
    "irregular_blob",
    "plump_oval",
    "tall_blob",
}

# Official shape/color pairs transcribed from rules/visuals/day1-v2/mascots.md.
OFFICIAL_MASCOT_PAIRS = {
    ("circle", "#F43F5E"),
    ("circle", "#07B6D5"),
    ("circle", "#111111"),
    ("circle", "#2563EA"),
    ("circle", "#24C0B4"),
    ("circle", "#F0CC0C"),
    ("squircle", "#13B8A7"),
    ("squircle", "#3B82F6"),
    ("squircle", "#E9B308"),
    ("squircle", "#85CC16"),
    ("squircle", "#F5CC16"),
    ("squircle", "#18C054"),
    ("squircle", "#8454F0"),
    ("squircle", "#F03C6C"),
    ("rounded_square", "#F87216"),
    ("rounded_square", "#18C054"),
    ("rounded_square", "#8454F0"),
    ("wide_rect", "#6366F1"),
    ("wide_rect", "#FC9C00"),
    ("plump_blob", "#23C55E"),
    ("plump_oval", "#2DB65E"),
    ("irregular_blob", "#F0405E"),
    ("tall_blob", "#3078F0"),
}

WHITE_BLOCK_TYPES = (
    "two_col_buckets_and_checklist",
    "steps_grid",
    "three_arms",
)
BLOCK_TYPES = WHITE_BLOCK_TYPES + ("scorecard_dashed",)
SUPPORTED_FORMATS = (
    "blueprint",
    "prompt_split",
    "prompt_window",
    "concept_hero",
    "checklist_table",
    "schedule_grid",
    "reference_index",
    "cover_slide",
)
SPLIT_TONES = ("rose", "green", "blue", "orange", "purple", "neutral")


class SpecError(ValueError):
    """Invalid spec content (CLI exit 2)."""


class OutputError(ValueError):
    """Invalid output path or alias (CLI exit 2)."""


class RenderError(RuntimeError):
    """Render-time failure (CLI exit 1)."""


CSS = r"""
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1060px;
  background: #FFFFFF;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  -webkit-font-smoothing: antialiased;
  color: #161616;
}
.frame {
  width: 1060px;
  padding: 24px 26px 22px 26px;
  background: #FFFFFF;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.sheet {
  width: 100%;
  background: #F4F3EF;
  border-radius: 32px;
  border: 1px solid #E5E3DC;
  overflow: hidden;
  position: relative;
  box-shadow: 0 2px 14px rgba(0, 0, 0, 0.035);
}
.hero-band {
  position: relative;
  padding: 22px 30px 24px 30px;
  background:
    radial-gradient(680px 270px at 36% 18%, rgba(255, 255, 255, 0.84) 0%, rgba(255, 255, 255, 0) 70%),
    linear-gradient(180deg, #ECEAE3 0%, #F4F3EF 100%);
  border-bottom: 1px solid #E5E3DC;
}
.top-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
  gap: 12px;
}
.eyebrow {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.14em;
  color: #8E8B83;
}
.top-badges {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.mini-chip {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: #5C5A54;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid #E2DFD7;
  padding: 5px 10px;
  border-radius: 9px;
}
.diagram-wrap {
  width: 100%;
  margin: 2px 0 18px 0;
  display: flex;
  justify-content: center;
}
.diagram-svg {
  width: 100%;
  max-width: 920px;
  height: auto;
  display: block;
  overflow: visible;
}
.hero-copy {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.hero-title {
  font-size: 48px;
  font-weight: 800;
  letter-spacing: -0.04em;
  line-height: 1.05;
  color: #111111;
  overflow-wrap: break-word;
}
.hero-sub {
  font-size: 33px;
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1.15;
  color: #96938B;
  margin-top: 3px;
  overflow-wrap: break-word;
}
.hero-credit {
  font-size: 14.5px;
  font-weight: 500;
  color: #7D7A72;
  margin-top: 9px;
  letter-spacing: -0.01em;
  overflow-wrap: break-word;
}
.hero-pills {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 15px;
}
.pill-dark {
  background: #141414;
  color: #FFFFFF;
  font-size: 13.5px;
  font-weight: 600;
  padding: 10px 22px;
  border-radius: 999px;
  letter-spacing: -0.01em;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.14);
}
.pill-light {
  background: #E8E6DF;
  color: #2B2A26;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12.5px;
  font-weight: 500;
  padding: 10px 20px;
  border-radius: 999px;
  border: 1px solid #DCD9D0;
}
.body-section {
  padding: 20px 24px 14px 24px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.card {
  background: #FFFFFF;
  border: 1px solid #E6E4DC;
  border-radius: 18px;
  padding: 17px 20px 16px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.025);
}
.card.dark {
  background: #121212;
  border: 1px solid #121212;
  color: #FFFFFF;
  box-shadow: 0 8px 22px rgba(0, 0, 0, 0.12);
  padding: 18px 22px 18px 22px;
}
.card.dashed {
  background: #FAF9F6;
  border: 1.5px dashed #CFCBC1;
  box-shadow: none;
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 11px;
  gap: 12px;
}
.card-head-left {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.step-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 20px;
  padding: 0 8px;
  border-radius: 999px;
  background: #141414;
  color: #FFFFFF;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.06em;
  white-space: nowrap;
}
.card.dark .step-pill {
  background: #FFFFFF;
  color: #111111;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 2.5px;
  flex-shrink: 0;
}
.dot-purple { background: #8454F0; }
.dot-pink { background: #F03C6C; }
.dot-green { background: #18C054; }
.dot-orange { background: #F87216; }
.dot-teal { background: #24C0B4; }
.dot-blue { background: #3B82F6; }
.card-label {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.1em;
  color: #524F49;
  overflow-wrap: break-word;
}
.card.dark .card-label { color: #C7C4BC; }
.card-tag {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.5px;
  color: #8E8B83;
  font-weight: 500;
  text-align: right;
  overflow-wrap: break-word;
}
.card.dark .card-tag { color: #8A877F; }
.mission-text {
  font-size: 15px;
  line-height: 1.54;
  color: #ECEAE4;
  font-weight: 450;
  letter-spacing: -0.005em;
  overflow-wrap: break-word;
}
.mission-note {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #262626;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  color: #A9A69E;
  line-height: 1.45;
  overflow-wrap: break-word;
}
.two-col {
  display: grid;
  grid-template-columns: 1.18fr 0.82fr;
  gap: 14px;
  align-items: stretch;
}
.bucket-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bucket-row {
  display: grid;
  grid-template-columns: 174px 1fr;
  gap: 12px;
  align-items: start;
  padding: 9px 11px;
  border-radius: 12px;
  background: #F8F7F4;
  border: 1px solid #ECEAE3;
}
.bucket-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.8px;
  font-weight: 700;
  color: #161616;
  padding-top: 1px;
  overflow-wrap: break-word;
}
.bucket-action {
  font-size: 12.5px;
  line-height: 1.42;
  color: #4F4C45;
  overflow-wrap: break-word;
}
.clean-list {
  display: flex;
  flex-direction: column;
}
.clean-item {
  padding: 10px 0;
  border-top: 1px solid #F0EFEA;
  display: grid;
  grid-template-columns: 22px 1fr;
  gap: 9px;
  align-items: start;
}
.clean-item:first-child { padding-top: 2px; border-top: none; }
.clean-item:last-child { padding-bottom: 0; }
.item-num {
  width: 20px;
  height: 20px;
  border-radius: 6px;
  background: #F0EFEA;
  color: #36342F;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.5px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 1px;
}
.item-body {
  font-size: 13px;
  line-height: 1.46;
  color: #4C4A43;
  overflow-wrap: break-word;
}
.steps-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.step-box {
  background: #F8F7F4;
  border: 1px solid #EAE8E1;
  border-radius: 13px;
  padding: 12px 14px;
}
.step-title {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #181818;
  margin-bottom: 5px;
  overflow-wrap: break-word;
}
.step-body {
  font-size: 12.6px;
  line-height: 1.46;
  color: #4D4A43;
  overflow-wrap: break-word;
}
.arms-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}
.arm-card {
  border-radius: 13px;
  padding: 11px 13px;
  border: 1px solid #E8E6DF;
  background: #FFFFFF;
}
.arm-head {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 5px;
}
.arm-pill {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.5px;
  font-weight: 700;
  color: #FFFFFF;
  padding: 2px 7px;
  border-radius: 6px;
  background: #141414;
  white-space: nowrap;
}
.arm-pill-purple { background: #8454F0; }
.arm-pill-pink { background: #F03C6C; }
.arm-pill-teal { background: #24C0B4; }
.arm-name {
  font-size: 13px;
  font-weight: 700;
  color: #141414;
  overflow-wrap: break-word;
}
.arm-desc {
  font-size: 12.2px;
  line-height: 1.42;
  color: #57544D;
  overflow-wrap: break-word;
}
.step4-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
.step4-box {
  background: #FFFFFF;
  border: 1px solid #E5E2D9;
  border-radius: 13px;
  padding: 12px 14px;
}
.step4-title {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.05em;
  color: #141414;
  margin-bottom: 5px;
  overflow-wrap: break-word;
}
.step4-body {
  font-size: 12.5px;
  line-height: 1.45;
  color: #524F48;
  overflow-wrap: break-word;
}
.sheet-footer {
  text-transform: uppercase;
  padding: 10px 26px 15px 26px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  color: #939088;
  letter-spacing: 0.04em;
}
.sheet-footer span {
  overflow-wrap: break-word;
  min-width: 0;
}
.footer-right { text-align: right; }
.handle-pill {
  margin-top: 14px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #111111;
  color: #FFFFFF;
  padding: 7px 17px 7px 10px;
  border-radius: 999px;
  font-family: 'Inter', sans-serif;
  font-size: 13.5px;
  font-weight: 600;
  letter-spacing: -0.01em;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.14);
}
.compact-hero {
  padding: 22px 28px 20px 28px;
  background:
    radial-gradient(640px 220px at 22% 0%, rgba(255, 255, 255, 0.85) 0%, rgba(255, 255, 255, 0) 70%),
    linear-gradient(180deg, #ECEAE3 0%, #F4F3EF 100%);
  border-bottom: 1px solid #E5E3DC;
}
.compact-title-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
}
.compact-title-col {
  min-width: 0;
  flex: 1;
}
.compact-title {
  font-size: 42px;
  font-weight: 800;
  letter-spacing: -0.04em;
  line-height: 1.06;
  color: #111111;
  overflow-wrap: break-word;
}
.compact-sub {
  font-size: 18.5px;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.28;
  color: #7D7A72;
  margin-top: 6px;
  overflow-wrap: break-word;
}
.compact-credit {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  font-weight: 500;
  color: #8E8B83;
  margin-top: 8px;
  overflow-wrap: break-word;
}
.prompt-window {
  background: #121212;
  border: 1px solid #1E1E22;
  border-radius: 20px;
  overflow: hidden;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.14);
  color: #FFFFFF;
}
.prompt-bar {
  background: #1A1A1E;
  border-bottom: 1px solid #28282E;
  padding: 11px 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.prompt-bar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.win-dots {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-right: 2px;
}
.win-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: #3A3A40;
}
.prompt-bar .step-pill {
  background: #FFFFFF;
  color: #111111;
}
.prompt-bar .card-label {
  color: #D2CFC7;
}
.prompt-bar .card-tag {
  color: #8F8C84;
}
.prompt-body {
  padding: 18px 22px 18px 22px;
}
.prompt-lead {
  font-size: 15.5px;
  line-height: 1.54;
  color: #F4F2EC;
  font-weight: 500;
  letter-spacing: -0.005em;
  overflow-wrap: break-word;
}
.prompt-steps {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.prompt-step {
  display: grid;
  grid-template-columns: 24px 1fr;
  gap: 10px;
  align-items: start;
}
.prompt-step-num {
  width: 22px;
  height: 22px;
  border-radius: 7px;
  background: #232328;
  border: 1px solid #32323A;
  color: #E8E6DF;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 1px;
}
.prompt-step-text {
  font-size: 14.5px;
  line-height: 1.52;
  color: #DFDDD6;
  font-weight: 430;
  overflow-wrap: break-word;
}
.prompt-note {
  padding: 12px 22px 13px 22px;
  background: #161619;
  border-top: 1px solid #26262C;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.5px;
  color: #A5A29A;
  line-height: 1.45;
  overflow-wrap: break-word;
}
.split-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  align-items: stretch;
}
.split-card {
  background: #FFFFFF;
  border: 1px solid #E6E4DC;
  border-radius: 18px;
  padding: 17px 19px 16px 19px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.025);
  display: flex;
  flex-direction: column;
}
.split-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 22px;
  padding: 0 9px;
  border-radius: 999px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  white-space: nowrap;
}
.split-pill-rose { background: #FEF2F2; color: #BE123C; border: 1px solid #FECDD3; }
.split-pill-green { background: #F0FDF4; color: #15803D; border: 1px solid #BBF7D0; }
.split-pill-blue { background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }
.split-pill-orange { background: #FFF7ED; color: #C2410C; border: 1px solid #FED7AA; }
.split-pill-purple { background: #F5F3FF; color: #6D28D9; border: 1px solid #DDD6FE; }
.split-pill-neutral { background: #F4F3EF; color: #2B2A26; border: 1px solid #DCD9D0; }
.split-list {
  display: flex;
  flex-direction: column;
}
.split-row {
  padding: 10px 0;
  border-top: 1px solid #F0EFEA;
  display: grid;
  grid-template-columns: 24px 1fr;
  gap: 10px;
  align-items: start;
}
.split-row:first-child { padding-top: 3px; border-top: none; }
.split-row:last-child { padding-bottom: 0; }
.split-mark {
  width: 22px;
  height: 22px;
  border-radius: 7px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 1px;
}
.split-mark-rose { background: #FEF2F2; color: #DC2626; border: 1px solid #FECACA; }
.split-mark-green { background: #F0FDF4; color: #16A34A; border: 1px solid #BBF7D0; }
.split-mark-blue { background: #EFF6FF; color: #2563EB; border: 1px solid #BFDBFE; }
.split-mark-orange { background: #FFF7ED; color: #EA580C; border: 1px solid #FED7AA; }
.split-mark-purple { background: #F5F3FF; color: #7C3AED; border: 1px solid #DDD6FE; }
.split-mark-neutral { background: #F0EFEA; color: #36342F; border: 1px solid #E2DFD7; }
.split-item-title {
  font-size: 13.5px;
  font-weight: 700;
  color: #141414;
  line-height: 1.3;
  overflow-wrap: break-word;
}
.split-item-body {
  font-size: 12.6px;
  line-height: 1.42;
  color: #524F48;
  margin-top: 2px;
  overflow-wrap: break-word;
}
.run-strip {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
.run-strip-2 { grid-template-columns: repeat(2, 1fr); }
.run-strip-4 { grid-template-columns: repeat(4, 1fr); }
.run-box {
  background: #FFFFFF;
  border: 1px solid #E6E4DC;
  border-radius: 15px;
  padding: 13px 15px;
}
.run-num {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #7D7A72;
  margin-bottom: 5px;
}
.run-title {
  font-size: 13.5px;
  font-weight: 700;
  color: #141414;
  margin-bottom: 3px;
  overflow-wrap: break-word;
}
.run-body {
  font-size: 12.5px;
  line-height: 1.44;
  color: #524F48;
  overflow-wrap: break-word;
}
.hero-banner-body {
  padding: 36px 34px 32px 34px;
  background:
    radial-gradient(760px 300px at 30% 12%, rgba(255, 255, 255, 0.9) 0%, rgba(255, 255, 255, 0) 70%),
    linear-gradient(180deg, #ECEAE3 0%, #F4F3EF 100%);
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.banner-title {
  font-size: 56px;
  font-weight: 800;
  letter-spacing: -0.045em;
  line-height: 1.03;
  color: #111111;
  overflow-wrap: break-word;
}
.banner-sub {
  font-size: 24px;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.3;
  color: #6B6860;
  max-width: 820px;
  overflow-wrap: break-word;
}
.banner-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}
.banner-callout {
  background: #121212;
  color: #F2F0EA;
  border-radius: 16px;
  padding: 15px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  box-shadow: 0 8px 22px rgba(0, 0, 0, 0.12);
}
.banner-callout-text {
  font-size: 15px;
  font-weight: 500;
  line-height: 1.45;
  overflow-wrap: break-word;
}
.rule-table {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.rule-row {
  display: grid;
  grid-template-columns: 230px 26px 1fr;
  gap: 12px;
  align-items: center;
  padding: 12px 15px;
  border-radius: 13px;
  background: #FFFFFF;
  border: 1px solid #E6E4DC;
}
.rule-left {
  font-size: 13.5px;
  font-weight: 700;
  color: #141414;
  overflow-wrap: break-word;
}
.rule-arrow {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  font-weight: 700;
  color: #8E8B83;
  text-align: center;
}
.rule-right {
  font-size: 13.2px;
  line-height: 1.44;
  color: #4C4A43;
  overflow-wrap: break-word;
}
.sched-grid {
  display: grid;
  gap: 10px;
  align-items: stretch;
}
.sched-col {
  background: #FFFFFF;
  border: 1px solid #E6E4DC;
  border-radius: 15px;
  padding: 12px 12px 13px 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.sched-day {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #FFFFFF;
  background: #141414;
  padding: 4px 8px;
  border-radius: 7px;
  align-self: flex-start;
}
.sched-item {
  font-size: 12.2px;
  line-height: 1.4;
  color: #3E3C36;
  padding-top: 6px;
  border-top: 1px solid #F0EFEA;
  overflow-wrap: break-word;
}
.sched-item:first-of-type { border-top: none; padding-top: 2px; }
.sched-summary {
  background: #121212;
  color: #EAE8E1;
  border-radius: 14px;
  padding: 13px 18px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  line-height: 1.45;
  overflow-wrap: break-word;
}
.index-grid {
  display: grid;
  gap: 12px;
  align-items: start;
}
.index-col {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.index-anchor {
  background: #121212;
  color: #FFFFFF;
  border-radius: 16px;
  padding: 16px 18px;
}
.index-anchor-title {
  font-size: 19px;
  font-weight: 800;
  letter-spacing: -0.025em;
  line-height: 1.18;
  margin-top: 8px;
  overflow-wrap: break-word;
}
.index-anchor-body {
  font-size: 12.5px;
  line-height: 1.45;
  color: #C7C4BC;
  margin-top: 6px;
  overflow-wrap: break-word;
}
.index-group {
  background: #FFFFFF;
  border: 1px solid #E6E4DC;
  border-radius: 16px;
  padding: 14px 16px;
}
.index-group-title {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10.8px;
  font-weight: 700;
  letter-spacing: 0.09em;
  color: #6B6860;
  margin-bottom: 8px;
  overflow-wrap: break-word;
}
.index-entry {
  padding: 6px 0;
  border-top: 1px solid #F1F0EB;
}
.index-entry:first-of-type { border-top: none; padding-top: 0; }
.index-cmd {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11.8px;
  font-weight: 700;
  color: #141414;
  overflow-wrap: break-word;
}
.index-desc {
  font-size: 12px;
  line-height: 1.38;
  color: #5A574F;
  margin-top: 1px;
  overflow-wrap: break-word;
}
.cover-body {
  padding: 56px 46px 46px 46px;
  min-height: 820px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background:
    radial-gradient(760px 380px at 30% 10%, rgba(255, 255, 255, 0.92) 0%, rgba(255, 255, 255, 0) 70%),
    linear-gradient(180deg, #ECEAE3 0%, #F4F3EF 100%);
}
.cover-main {
  margin: 48px 0 36px 0;
}
.cover-title {
  font-size: 74px;
  font-weight: 800;
  letter-spacing: -0.05em;
  line-height: 0.98;
  color: #111111;
  overflow-wrap: break-word;
}
.cover-sub {
  font-size: 26px;
  font-weight: 600;
  letter-spacing: -0.025em;
  line-height: 1.32;
  color: #7D7A72;
  margin-top: 20px;
  max-width: 780px;
  overflow-wrap: break-word;
}
.cover-index {
  border-top: 1px solid #DCD9D0;
  padding-top: 20px;
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px 24px;
}
.cover-index-item {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12.5px;
  font-weight: 600;
  color: #3E3C36;
  overflow-wrap: break-word;
}
"""

MEASURE_SCRIPT = """<script>
(function () {
  function overlaps(a, b, slack) {
    return a.left < b.right - slack && a.right > b.left + slack &&
      a.top < b.bottom - slack && a.bottom > b.top + slack;
  }
  function measure() {
    var frame = document.querySelector(".frame");
    if (!frame) { return; }
    var height = Math.ceil(frame.getBoundingClientRect().height);
    var overflow = 0;
    var root = document.documentElement;
    var body = document.body;
    if (root.scrollWidth > 1060 || body.scrollWidth > 1060) { overflow = 1; }
    if (frame.scrollWidth > frame.clientWidth + 1) { overflow = 1; }
    var nodes = frame.querySelectorAll("*");
    for (var i = 0; i < nodes.length; i += 1) {
      var el = nodes[i];
      var rect = el.getBoundingClientRect();
      if (rect.width > 0 && (rect.left < -0.5 || rect.right > 1060.5)) { overflow = 1; }
      if (!(el instanceof SVGElement) && typeof el.scrollWidth === "number" && el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 1) { overflow = 1; }
    }
    var svg = frame.querySelector("svg.diagram-svg");
    if (svg) {
      var svgRect = svg.getBoundingClientRect();
      var regions = [];
      var groups = svg.querySelectorAll("g.node-region");
      for (var g = 0; g < groups.length; g += 1) {
        regions.push(groups[g].getBoundingClientRect());
      }
      var labels = svg.querySelectorAll("text:not(.node-marker)");
      var labelRects = [];
      for (var t = 0; t < labels.length; t += 1) {
        var tr = labels[t].getBoundingClientRect();
        if (tr.width <= 0) { continue; }
        if (tr.left < svgRect.left - 0.5 || tr.right > svgRect.right + 0.5 ||
            tr.top < svgRect.top - 0.5 || tr.bottom > svgRect.bottom + 0.5) { overflow = 1; }
        for (var r = 0; r < regions.length; r += 1) {
          if (overlaps(tr, regions[r], 1)) { overflow = 1; }
        }
        for (var p = 0; p < labelRects.length; p += 1) {
          if (overlaps(tr, labelRects[p], 2)) { overflow = 1; }
        }
        labelRects.push(tr);
      }
    }
    root.setAttribute("data-sheet-height", String(height));
    root.setAttribute("data-sheet-overflow", String(overflow));
  }
  if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
    document.fonts.ready.then(measure).catch(measure);
  } else {
    measure();
  }
  window.addEventListener("load", measure);
})();
</script>"""
MEASURE_SCRIPT_BODY = MEASURE_SCRIPT[len("<script>"):-len("</script>")]
MEASURE_SCRIPT_SHA256 = base64.b64encode(
    hashlib.sha256(MEASURE_SCRIPT_BODY.encode("utf-8")).digest()
).decode("ascii")
MEASURE_CSP_META = (
    '<meta http-equiv="Content-Security-Policy" content="'
    "default-src 'none'; style-src 'unsafe-inline'; "
    f"script-src 'sha256-{MEASURE_SCRIPT_SHA256}'; img-src 'none'"
    '" />'
)


def _s(value, field, max_len):
    if not isinstance(value, str):
        raise SpecError(f"{field} must be a string")
    if CONTROL_RE.search(value):
        raise SpecError(f"{field} contains a control character")
    s = value.strip()
    if not s:
        raise SpecError(f"{field} must be a nonempty string")
    if len(s) > max_len:
        raise SpecError(f"{field} is too long ({len(s)} > {max_len})")
    _check_copy(s, field)
    return s


def _check_copy(s, field):
    if CONTROL_RE.search(s):
        raise SpecError(f"{field} contains a control character")
    if DASH_RE.search(s):
        raise SpecError(f"{field} contains an em or en dash")
    if "--" in s:
        raise SpecError(f"{field} contains a double hyphen")
    scan = URL_STRIP_RE.sub(" ", s)
    if HASHTAG_RE.search(scan):
        raise SpecError(f"{field} contains hashtag copy")
    if PRIVATE_GOAL_RE.search(scan):
        raise SpecError(f"{field} contains a private goal")


def _require_obj(value, field, required, optional):
    if not isinstance(value, dict):
        raise SpecError(f"{field} must be an object")
    keys = set(value.keys())
    unknown = sorted(keys - required - optional)
    if unknown:
        raise SpecError(f"{field} has unknown key(s): {', '.join(unknown)}")
    missing = sorted(required - keys)
    if missing:
        raise SpecError(f"{field} is missing key(s): {', '.join(missing)}")
    return value


def _require_list(value, field, min_len, max_len=None):
    if not isinstance(value, list):
        raise SpecError(f"{field} must be a list")
    if len(value) < min_len:
        raise SpecError(f"{field} must contain at least {min_len} item(s)")
    if max_len is not None and len(value) > max_len:
        raise SpecError(f"{field} must contain at most {max_len} item(s)")
    return value


def _validate_head(value, field):
    obj = _require_obj(value, field, {"pill", "label", "tag"}, set())
    return {
        "pill": _s(obj["pill"], f"{field}.pill", 24),
        "label": _s(obj["label"], f"{field}.label", 80),
        "tag": _s(obj["tag"], f"{field}.tag", 80),
    }


def _validate_pair(value, field):
    obj = _require_obj(value, field, {"title", "text"}, set())
    return {
        "title": _s(obj["title"], f"{field}.title", 60),
        "text": _s(obj["text"], f"{field}.text", 320),
    }


def _validate_mascot(value, field):
    obj = _require_obj(value, field, {"shape", "color"}, set())
    shape = _s(obj["shape"], f"{field}.shape", 32).lower()
    if shape not in OFFICIAL_SHAPES:
        raise SpecError(f"{field}.shape must be an official mascot silhouette")
    color_val = obj["color"]
    if not isinstance(color_val, str):
        raise SpecError(f"{field}.color must be a string")
    if CONTROL_RE.search(color_val):
        raise SpecError(f"{field}.color contains a control character")
    color_raw = color_val.strip()
    if not HEX_COLOR_RE.fullmatch(color_raw):
        raise SpecError(f"{field}.color must be a 6-digit hex color")
    color = color_raw.upper()
    if (shape, color) not in OFFICIAL_MASCOT_PAIRS:
        raise SpecError(f"{field} is not an official mascot shape/color pair")
    return {"shape": shape, "color": color}


def _validate_diagram(value, bot_subject):
    nodes = _require_list(value, "diagram", 2, 4)
    out = []
    seen_shapes = set()
    for i, node_value in enumerate(nodes):
        field = f"diagram[{i}]"
        node = _require_obj(node_value, field, {"label", "sublabel"}, {"mascot"})
        item = {
            "label": _s(node["label"], f"{field}.label", 18),
            "sublabel": _s(node["sublabel"], f"{field}.sublabel", 22),
        }
        if "mascot" in node:
            if not bot_subject:
                raise SpecError(f"{field}.mascot requires bot_subject true")
            mascot = _validate_mascot(node["mascot"], f"{field}.mascot")
            if mascot["shape"] in seen_shapes:
                raise SpecError(
                    f"{field}.mascot repeats silhouette {mascot['shape']}"
                )
            seen_shapes.add(mascot["shape"])
            item["mascot"] = mascot
        out.append(item)
    return out


def _has_source_target(body):
    return bool(
        SOURCE_URL_RE.search(body)
        or SOURCE_GITHUB_RE.search(body)
        or SOURCE_FILE_RE.search(body)
        or SOURCE_COMMIT_RE.search(body)
    )


def _validate_source_footer(value):
    if not isinstance(value, str):
        raise SpecError("source_footer must be a string")
    if CONTROL_RE.search(value):
        raise SpecError("source_footer contains a control character")
    raw = value.strip()
    if not raw:
        raise SpecError("source_footer must be a nonempty string")
    match = re.match(r"^SOURCE:\s*", raw, flags=re.I)
    body = raw[match.end():].strip() if match else raw
    if not body:
        raise SpecError("source_footer must include a source after SOURCE:")
    if re.search(r"SOURCE:", body, flags=re.I):
        raise SpecError("source_footer must contain exactly one SOURCE: prefix")
    if len(body) > 172:
        raise SpecError(f"source_footer is too long ({len(body)} > 172)")
    _check_copy(body, "source_footer")
    if not SOURCE_LINT_RE.search(body) or not _has_source_target(body):
        raise SpecError(
            "source_footer must contain a verified URL or file/commit citation"
        )
    return "SOURCE: " + body


def _validate_block(value, field):
    if not isinstance(value, dict):
        raise SpecError(f"{field} must be an object")
    btype = value.get("type")
    if not isinstance(btype, str) or btype not in BLOCK_TYPES:
        raise SpecError(f"{field}.type must be one of: {', '.join(BLOCK_TYPES)}")
    if btype == "two_col_buckets_and_checklist":
        obj = _require_obj(
            value, field, {"type", "left", "right", "buckets", "checklist"}, set()
        )
        buckets = _require_list(obj["buckets"], f"{field}.buckets", 1, 8)
        checklist = _require_list(obj["checklist"], f"{field}.checklist", 1, 10)
        return {
            "type": btype,
            "left": _validate_head(obj["left"], f"{field}.left"),
            "right": _validate_head(obj["right"], f"{field}.right"),
            "buckets": [
                _validate_pair(item, f"{field}.buckets[{i}]")
                for i, item in enumerate(buckets)
            ],
            "checklist": [
                _s(item, f"{field}.checklist[{i}]", 200)
                for i, item in enumerate(checklist)
            ],
        }
    if btype == "steps_grid":
        obj = _require_obj(value, field, {"type", "head", "steps"}, set())
        steps = _require_list(obj["steps"], f"{field}.steps", 1, 8)
        return {
            "type": btype,
            "head": _validate_head(obj["head"], f"{field}.head"),
            "steps": [
                _validate_pair(item, f"{field}.steps[{i}]")
                for i, item in enumerate(steps)
            ],
        }
    if btype == "three_arms":
        obj = _require_obj(value, field, {"type", "head", "arms"}, set())
        arms = _require_list(obj["arms"], f"{field}.arms", 3, 3)
        return {
            "type": btype,
            "head": _validate_head(obj["head"], f"{field}.head"),
            "arms": [
                _validate_pair(item, f"{field}.arms[{i}]")
                for i, item in enumerate(arms)
            ],
        }
    obj = _require_obj(value, field, {"type", "head", "cells"}, set())
    cells = _require_list(obj["cells"], f"{field}.cells", 3, 3)
    return {
        "type": btype,
        "head": _validate_head(obj["head"], f"{field}.head"),
        "cells": [
            _validate_pair(item, f"{field}.cells[{i}]")
            for i, item in enumerate(cells)
        ],
    }


def _validate_prompt_box(value, field):
    obj = _require_obj(
        value,
        field,
        {"pill", "label", "tag"},
        {"text", "lead", "steps", "note"},
    )
    out = {
        "pill": _s(obj["pill"], f"{field}.pill", 24),
        "label": _s(obj["label"], f"{field}.label", 64),
        "tag": _s(obj["tag"], f"{field}.tag", 64),
    }
    has_text = "text" in obj
    has_lead = "lead" in obj
    has_steps = "steps" in obj
    if not has_text and not has_lead and not has_steps:
        raise SpecError(f"{field} must include text, lead, or steps")
    if has_text:
        out["text"] = _s(obj["text"], f"{field}.text", 640)
    if has_lead:
        out["lead"] = _s(obj["lead"], f"{field}.lead", 260)
    if has_steps:
        steps = _require_list(obj["steps"], f"{field}.steps", 1, 6)
        out["steps"] = [_s(item, f"{field}.steps[{i}]", 220) for i, item in enumerate(steps)]
    if "note" in obj:
        out["note"] = _s(obj["note"], f"{field}.note", 260)
    return out


def _validate_split_col(value, field):
    obj = _require_obj(
        value,
        field,
        {"pill", "label", "tag", "tone", "items"},
        {"mark"},
    )
    tone = _s(obj["tone"], f"{field}.tone", 16).lower()
    if tone not in SPLIT_TONES:
        raise SpecError(f"{field}.tone must be one of: {', '.join(SPLIT_TONES)}")
    default_mark = "x" if tone == "rose" else ("+" if tone == "green" else "•")
    mark = _s(obj["mark"], f"{field}.mark", 2) if "mark" in obj else default_mark
    items = _require_list(obj["items"], f"{field}.items", 2, 6)
    return {
        "pill": _s(obj["pill"], f"{field}.pill", 24),
        "label": _s(obj["label"], f"{field}.label", 64),
        "tag": _s(obj["tag"], f"{field}.tag", 64),
        "tone": tone,
        "mark": mark,
        "items": [_validate_pair(item, f"{field}.items[{i}]") for i, item in enumerate(items)],
    }


def _validate_compact_chrome(obj, out):
    out["eyebrow"] = _s(obj["eyebrow"], "eyebrow", 80)
    chips = _require_list(obj["chips"], "chips", 1, 2)
    out["chips"] = [_s(c, f"chips[{i}]", 36) for i, c in enumerate(chips)]
    title = _s(obj["title"], "title", 72)
    words = title.split()
    if not (2 <= len(words) <= 8):
        raise SpecError(f"title must be 2 to 8 words (got {len(words)})")
    out["title"] = title
    out["subtitle"] = _s(obj["subtitle"], "subtitle", 160)
    if "credit" in obj:
        out["credit"] = _s(obj["credit"], "credit", 120)
    if "action_pill" in obj:
        out["action_pill"] = _s(obj["action_pill"], "action_pill", 40)
    if "source_footer" in obj and obj["source_footer"] is not None:
        out["source_footer"] = _validate_source_footer(obj["source_footer"])
    else:
        out["source_footer"] = ""
    out["sheet_type"] = _s(obj["sheet_type"], "sheet_type", 32)
    if "alt" in obj:
        out["alt"] = _s(obj["alt"], "alt", 320)
    else:
        out["alt"] = f"{out['title']}. {out['subtitle']}"


def _validate_blueprint_spec(spec):
    obj = _require_obj(
        spec,
        "sheet",
        {
            "eyebrow",
            "chips",
            "title",
            "subtitle",
            "pills",
            "anchor_card",
            "sections",
            "sheet_type",
        },
        {"format", "credit", "diagram", "bot_subject", "alt", "source_footer"},
    )
    out = {"format": "blueprint"}
    out["eyebrow"] = _s(obj["eyebrow"], "eyebrow", 80)
    chips = _require_list(obj["chips"], "chips", 1, 2)
    out["chips"] = [_s(c, f"chips[{i}]", 32) for i, c in enumerate(chips)]
    title = _s(obj["title"], "title", 64)
    words = title.split()
    if not (3 <= len(words) <= 6):
        raise SpecError(f"title must be 3 to 6 words (got {len(words)})")
    out["title"] = title
    subtitle = _s(obj["subtitle"], "subtitle", 160)
    parts = subtitle.split("·")
    if len(parts) != 3 or any(not p.strip() for p in parts):
        raise SpecError("subtitle must have three nonempty middot-separated parts")
    out["subtitle"] = subtitle
    if "credit" in obj:
        out["credit"] = _s(obj["credit"], "credit", 120)
    pills = _require_obj(obj["pills"], "pills", {"dark", "light"}, set())
    out["pills"] = {
        "dark": _s(pills["dark"], "pills.dark", 48),
        "light": _s(pills["light"], "pills.light", 48),
    }
    bot_subject = obj.get("bot_subject", False)
    if not isinstance(bot_subject, bool):
        raise SpecError("bot_subject must be a boolean")
    if bot_subject:
        out["bot_subject"] = True
    if "diagram" in obj:
        out["diagram"] = _validate_diagram(obj["diagram"], bot_subject)
    anchor = _require_obj(
        obj["anchor_card"],
        "anchor_card",
        {"pill", "label", "tag", "text"},
        {"note"},
    )
    out["anchor_card"] = {
        "pill": _s(anchor["pill"], "anchor_card.pill", 24),
        "label": _s(anchor["label"], "anchor_card.label", 64),
        "tag": _s(anchor["tag"], "anchor_card.tag", 64),
        "text": _s(anchor["text"], "anchor_card.text", 420),
    }
    if "note" in anchor:
        out["anchor_card"]["note"] = _s(anchor["note"], "anchor_card.note", 260)
    sections = _require_list(obj["sections"], "sections", 3, 4)
    blocks = [_validate_block(block, f"sections[{i}]") for i, block in enumerate(sections)]
    if blocks[-1]["type"] != "scorecard_dashed":
        raise SpecError("sections must end with exactly one scorecard_dashed block")
    white = blocks[:-1]
    if any(b["type"] == "scorecard_dashed" for b in white):
        raise SpecError("scorecard_dashed may appear only as the final block")
    types = [b["type"] for b in white]
    if len(types) not in (2, 3):
        raise SpecError("use two or three white layouts then one final dashed block")
    if len(set(types)) != len(types):
        raise SpecError("white layout types must be distinct")
    out["sections"] = blocks
    if "source_footer" in obj and obj["source_footer"] is not None:
        out["source_footer"] = _validate_source_footer(obj["source_footer"])
    else:
        out["source_footer"] = ""
    out["sheet_type"] = _s(obj["sheet_type"], "sheet_type", 32)
    if "alt" in obj:
        out["alt"] = _s(obj["alt"], "alt", 300)
    else:
        out["alt"] = f"{out['title']}. {out['subtitle']}"
    return out


def validate_spec(spec):
    if not isinstance(spec, dict):
        raise SpecError("sheet must be an object")
    fmt_raw = spec.get("format", "blueprint")
    if not isinstance(fmt_raw, str):
        raise SpecError("format must be a string")
    fmt = fmt_raw.strip().lower()
    if fmt not in SUPPORTED_FORMATS:
        raise SpecError(f"format must be one of: {', '.join(SUPPORTED_FORMATS)}")
    if fmt == "blueprint":
        return _validate_blueprint_spec(spec)
    common_req = {"format", "eyebrow", "chips", "title", "subtitle", "sheet_type"}
    common_opt = {"credit", "action_pill", "source_footer", "alt"}
    out = {"format": fmt}
    if fmt == "prompt_split":
        obj = _require_obj(
            spec,
            "sheet",
            common_req | {"prompt", "left_col", "right_col"},
            common_opt,
        )
        _validate_compact_chrome(obj, out)
        out["prompt"] = _validate_prompt_box(obj["prompt"], "prompt")
        out["left_col"] = _validate_split_col(obj["left_col"], "left_col")
        out["right_col"] = _validate_split_col(obj["right_col"], "right_col")
        return out
    if fmt == "prompt_window":
        obj = _require_obj(
            spec,
            "sheet",
            common_req | {"prompt", "steps"},
            common_opt,
        )
        _validate_compact_chrome(obj, out)
        out["prompt"] = _validate_prompt_box(obj["prompt"], "prompt")
        steps = _require_list(obj["steps"], "steps", 2, 4)
        out["steps"] = [_validate_pair(item, f"steps[{i}]") for i, item in enumerate(steps)]
        return out
    if fmt == "concept_hero":
        obj = _require_obj(
            spec,
            "sheet",
            common_req | {"pills"},
            common_opt | {"diagram", "bot_subject", "callout"},
        )
        _validate_compact_chrome(obj, out)
        pills = _require_list(obj["pills"], "pills", 1, 4)
        out["pills"] = [_s(p, f"pills[{i}]", 40) for i, p in enumerate(pills)]
        bot_subject = obj.get("bot_subject", False)
        if not isinstance(bot_subject, bool):
            raise SpecError("bot_subject must be a boolean")
        if bot_subject:
            out["bot_subject"] = True
        if "diagram" in obj:
            out["diagram"] = _validate_diagram(obj["diagram"], bot_subject)
        if "callout" in obj:
            co = _require_obj(obj["callout"], "callout", {"pill", "text"}, set())
            out["callout"] = {
                "pill": _s(co["pill"], "callout.pill", 24),
                "text": _s(co["text"], "callout.text", 200),
            }
        return out
    if fmt == "checklist_table":
        obj = _require_obj(
            spec,
            "sheet",
            common_req,
            common_opt | {"rows", "left_col", "right_col"},
        )
        _validate_compact_chrome(obj, out)
        has_rows = "rows" in obj
        has_split = "left_col" in obj or "right_col" in obj
        if has_rows == has_split:
            raise SpecError("checklist_table requires either rows or left_col + right_col")
        if has_rows:
            rows = _require_list(obj["rows"], "rows", 3, 8)
            out["rows"] = [
                {
                    "left": _s(_require_obj(r, f"rows[{i}]", {"left", "right"}, set())["left"], f"rows[{i}].left", 80),
                    "right": _s(r["right"], f"rows[{i}].right", 220),
                }
                for i, r in enumerate(rows)
            ]
        else:
            if "left_col" not in obj or "right_col" not in obj:
                raise SpecError("checklist_table split mode requires both left_col and right_col")
            out["left_col"] = _validate_split_col(obj["left_col"], "left_col")
            out["right_col"] = _validate_split_col(obj["right_col"], "right_col")
        return out
    if fmt == "schedule_grid":
        obj = _require_obj(
            spec,
            "sheet",
            common_req | {"columns"},
            common_opt | {"summary"},
        )
        _validate_compact_chrome(obj, out)
        cols = _require_list(obj["columns"], "columns", 3, 7)
        out_cols = []
        for i, col_val in enumerate(cols):
            cobj = _require_obj(col_val, f"columns[{i}]", {"day", "items"}, set())
            citems = _require_list(cobj["items"], f"columns[{i}].items", 1, 5)
            out_cols.append({
                "day": _s(cobj["day"], f"columns[{i}].day", 24),
                "items": [_s(it, f"columns[{i}].items[{j}]", 120) for j, it in enumerate(citems)],
            })
        out["columns"] = out_cols
        if "summary" in obj:
            out["summary"] = _s(obj["summary"], "summary", 220)
        return out
    if fmt == "reference_index":
        obj = _require_obj(
            spec,
            "sheet",
            common_req | {"columns"},
            common_opt | {"anchor"},
        )
        _validate_compact_chrome(obj, out)
        cols = _require_list(obj["columns"], "columns", 2, 3)
        out_cols = []
        for i, col_val in enumerate(cols):
            groups = _require_list(col_val, f"columns[{i}]", 1, 4)
            out_groups = []
            for j, gval in enumerate(groups):
                gobj = _require_obj(gval, f"columns[{i}][{j}]", {"title", "entries"}, set())
                entries = _require_list(gobj["entries"], f"columns[{i}][{j}].entries", 1, 8)
                out_entries = []
                for k, ev in enumerate(entries):
                    eobj = _require_obj(ev, f"columns[{i}][{j}].entries[{k}]", {"cmd", "desc"}, set())
                    out_entries.append({
                        "cmd": _s(eobj["cmd"], f"columns[{i}][{j}].entries[{k}].cmd", 48),
                        "desc": _s(eobj["desc"], f"columns[{i}][{j}].entries[{k}].desc", 120),
                    })
                out_groups.append({
                    "title": _s(gobj["title"], f"columns[{i}][{j}].title", 48),
                    "entries": out_entries,
                })
            out_cols.append(out_groups)
        out["columns"] = out_cols
        if "anchor" in obj:
            aobj = _require_obj(obj["anchor"], "anchor", {"pill", "title", "text"}, set())
            out["anchor"] = {
                "pill": _s(aobj["pill"], "anchor.pill", 24),
                "title": _s(aobj["title"], "anchor.title", 64),
                "text": _s(aobj["text"], "anchor.text", 200),
            }
        return out
    # cover_slide
    obj = _require_obj(
        spec,
        "sheet",
        common_req | {"index_items"},
        common_opt | {"pills"},
    )
    _validate_compact_chrome(obj, out)
    items = _require_list(obj["index_items"], "index_items", 2, 6)
    out["index_items"] = [_s(it, f"index_items[{i}]", 80) for i, it in enumerate(items)]
    if "pills" in obj:
        pills = _require_list(obj["pills"], "pills", 1, 3)
        out["pills"] = [_s(p, f"pills[{i}]", 40) for i, p in enumerate(pills)]
    return out


def _node_centers(count):
    if count < 2:
        return [460.0]
    return [110.0 + i * (700.0 / (count - 1)) for i in range(count)]


def _mascot_markup(shape, fill_attr):
    if shape == "circle":
        body = f'<circle cx="0" cy="0" r="26" fill="{fill_attr}"/>'
    elif shape == "squircle":
        body = f'<rect x="-26" y="-26" width="52" height="52" rx="16" fill="{fill_attr}"/>'
    elif shape == "rounded_square":
        body = f'<rect x="-25" y="-25" width="50" height="50" rx="12" fill="{fill_attr}"/>'
    elif shape == "wide_rect":
        body = f'<rect x="-32" y="-20" width="64" height="40" rx="16" fill="{fill_attr}"/>'
    elif shape == "plump_blob":
        body = f'<ellipse cx="0" cy="0" rx="29" ry="24" fill="{fill_attr}"/>'
    elif shape == "plump_oval":
        body = f'<ellipse cx="0" cy="0" rx="30" ry="22" fill="{fill_attr}"/>'
    elif shape == "irregular_blob":
        body = (
            f'<path d="M -28 -4 C -28 -20 -12 -28 2 -26 C 18 -24 29 -14 28 2 '
            f'C 27 18 12 27 -3 26 C -19 25 -28 14 -28 -4 Z" fill="{fill_attr}"/>'
        )
    else:
        body = (
            f'<path d="M -18 24 C -28 12 -28 -12 -18 -24 C -8 -35 8 -35 18 -24 '
            f'C 28 -12 28 12 18 24 C 10 32 -10 32 -18 24 Z" fill="{fill_attr}"/>'
        )
    eyes = (
        '<rect x="-10" y="-9" width="5.8" height="15" rx="2.9" fill="#FFFFFF" '
        'transform="rotate(14 -7.1 -1.5)"/>'
        '<rect x="4.2" y="-9" width="5.8" height="15" rx="2.9" fill="#FFFFFF" '
        'transform="rotate(14 7.1 -1.5)"/>'
    )
    return body + eyes


def _build_html(s):
    texts = []
    esc = lambda value: html.escape(value, quote=True)

    def emit(value, *, upper=False):
        text = value.upper() if upper else value
        texts.append(text)
        return html.escape(text, quote=True)

    def render_top_meta():
        out = [
            '<div class="top-meta">',
            f'<div class="eyebrow">{emit(s["eyebrow"], upper=True)}</div>',
            '<div class="top-badges">',
        ]
        for chip in s["chips"]:
            out.append(f'<div class="mini-chip">{emit(chip, upper=True)}</div>')
        out.append("</div></div>")
        return "".join(out)

    def render_compact_header():
        out = [
            '<div class="compact-hero">',
            render_top_meta(),
            '<div class="compact-title-row">',
            '<div class="compact-title-col">',
            f'<div class="compact-title">{emit(s["title"])}</div>',
            f'<div class="compact-sub">{emit(s["subtitle"])}</div>',
        ]
        if "credit" in s:
            out.append(f'<div class="compact-credit">{emit(s["credit"])}</div>')
        out.append("</div>")
        if "action_pill" in s:
            out.append(f'<div class="pill-dark">{emit(s["action_pill"])}</div>')
        out.append("</div></div>")
        return "".join(out)

    def render_prompt_window(prompt):
        out = [
            '<div class="prompt-window">',
            '<div class="prompt-bar">',
            '<div class="prompt-bar-left">',
            '<span class="win-dots"><span class="win-dot"></span><span class="win-dot"></span><span class="win-dot"></span></span>',
            f'<span class="step-pill">{emit(prompt["pill"], upper=True)}</span>',
            f'<span class="card-label">{emit(prompt["label"], upper=True)}</span>',
            "</div>",
            f'<span class="card-tag">{emit(prompt["tag"], upper=True)}</span>',
            "</div>",
            '<div class="prompt-body">',
        ]
        if "lead" in prompt:
            out.append(f'<div class="prompt-lead">{emit(prompt["lead"])}</div>')
        if "text" in prompt:
            out.append(f'<div class="prompt-lead">{emit(prompt["text"])}</div>')
        if "steps" in prompt:
            out.append('<div class="prompt-steps">')
            for idx, step in enumerate(prompt["steps"], 1):
                out.append(
                    '<div class="prompt-step">'
                    f'<div class="prompt-step-num">{emit(str(idx))}</div>'
                    f'<div class="prompt-step-text">{emit(step)}</div>'
                    "</div>"
                )
            out.append("</div>")
        out.append("</div>")
        if "note" in prompt:
            out.append(f'<div class="prompt-note">{emit(prompt["note"])}</div>')
        out.append("</div>")
        return "".join(out)

    def render_split_card(col):
        tone = col["tone"]
        out = [
            '<div class="split-card">',
            '<div class="card-head"><div class="card-head-left">',
            f'<span class="split-pill split-pill-{tone}">{emit(col["pill"], upper=True)}</span>',
            f'<span class="card-label">{emit(col["label"], upper=True)}</span>',
            "</div>",
            f'<span class="card-tag">{emit(col["tag"], upper=True)}</span>',
            "</div>",
            '<div class="split-list">',
        ]
        mark_html = esc(col["mark"])
        for item in col["items"]:
            out.append(
                '<div class="split-row">'
                f'<div class="split-mark split-mark-{tone}">{mark_html}</div>'
                '<div>'
                f'<div class="split-item-title">{emit(item["title"])}</div>'
                f'<div class="split-item-body">{emit(item["text"])}</div>'
                "</div></div>"
            )
        out.append("</div></div>")
        return "".join(out)

    def render_head(head, dot_class):
        return (
            '<div class="card-head"><div class="card-head-left">'
            f'<span class="dot {dot_class}"></span>'
            f'<span class="step-pill">{emit(head["pill"], upper=True)}</span>'
            f'<span class="card-label">{emit(head["label"], upper=True)}</span>'
            "</div>"
            f'<span class="card-tag">{emit(head["tag"], upper=True)}</span>'
            "</div>"
        )

    def render_diagram(nodes):
        centers = _node_centers(len(nodes))
        parts = [
            '<div class="diagram-wrap">',
            '<svg class="diagram-svg" viewBox="0 0 920 176" '
            'xmlns="http://www.w3.org/2000/svg">',
            "<defs>",
            '<filter id="cardShadow" x="-15%" y="-15%" width="130%" height="140%">',
            '<feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#000000" flood-opacity="0.09"/>',
            "</filter>",
            "</defs>",
        ]
        for i in range(len(nodes) - 1):
            x1 = centers[i] + 48.0
            x2 = centers[i + 1] - 48.0
            parts.append(
                f'<line x1="{x1:.2f}" y1="74" x2="{x2:.2f}" y2="74" '
                'stroke="#D5D2CA" stroke-width="2"/>'
            )
        for i, node in enumerate(nodes):
            cx = centers[i]
            parts.append(
                '<g class="node-region" filter="url(#cardShadow)">'
                f'<rect x="{cx - 42:.2f}" y="32" width="84" height="84" rx="22" '
                'fill="#FFFFFF" stroke="#E5E3DC" stroke-width="1"/>'
            )
            mascot = node.get("mascot")
            if mascot:
                fill_attr = html.escape(mascot["color"], quote=True)
                parts.append(
                    f'<g transform="translate({cx:.2f},74)">'
                    f'{_mascot_markup(mascot["shape"], fill_attr)}</g>'
                )
            else:
                parts.append(
                    f'<g transform="translate({cx:.2f},74)">'
                    '<rect x="-23" y="-11" width="46" height="22" rx="11" '
                    'fill="#F4F3EF" stroke="#D5D2CA" stroke-width="1"/>'
                    '<text class="node-marker" x="0" y="3.5" text-anchor="middle" '
                    'font-family="Inter, sans-serif" font-size="9.5" '
                    'font-weight="700" letter-spacing="0.08em" '
                    f'fill="#6B6861">{emit(f"NODE {i + 1}", upper=True)}</text>'
                    "</g>"
                )
            parts.append("</g>")
            parts.append(
                f'<text x="{cx:.2f}" y="139" text-anchor="middle" '
                'font-family="Inter, sans-serif" font-size="12.5" font-weight="700" '
                f'fill="#141414">{emit(node["label"])}</text>'
            )
            parts.append(
                f'<text x="{cx:.2f}" y="155" text-anchor="middle" '
                'font-family="Inter, sans-serif" font-size="10.5" font-weight="500" '
                f'fill="#8C8982">{emit(node["sublabel"])}</text>'
            )
        parts.append("</svg>")
        parts.append("</div>")
        return "".join(parts)

    def render_block(block, index):
        btype = block["type"]
        accent_classes = ["dot-blue", "dot-green", "dot-orange"]
        if btype == "two_col_buckets_and_checklist":
            left_card = [
                '<div class="card">',
                render_head(block["left"], "dot-blue"),
                '<div class="bucket-list">',
            ]
            for bucket in block["buckets"]:
                left_card.append(
                    '<div class="bucket-row"><div class="bucket-badge">'
                    f'{emit(bucket["title"], upper=True)}</div>'
                    f'<div class="bucket-action">{emit(bucket["text"])}</div></div>'
                )
            left_card.append("</div></div>")
            right_card = [
                '<div class="card">',
                render_head(block["right"], "dot-green"),
                '<div class="clean-list">',
            ]
            for number, item in enumerate(block["checklist"], 1):
                right_card.append(
                    '<div class="clean-item">'
                    f'<div class="item-num">{emit(str(number))}</div>'
                    f'<div class="item-body">{emit(item)}</div></div>'
                )
            right_card.append("</div></div>")
            return (
                '<div class="two-col">'
                + "".join(left_card)
                + "".join(right_card)
                + "</div>"
            )
        if btype == "steps_grid":
            parts = [
                '<div class="card">',
                render_head(block["head"], accent_classes[index % len(accent_classes)]),
                '<div class="steps-grid">',
            ]
            for number, step in enumerate(block["steps"], 1):
                step_label = emit(f"STEP {number} · {step['title']}", upper=True)
                parts.append(
                    '<div class="step-box">'
                    f'<div class="step-title">{step_label}</div>'
                    f'<div class="step-body">{emit(step["text"])}</div></div>'
                )
            parts.append("</div></div>")
            return "".join(parts)
        if btype == "three_arms":
            parts = [
                '<div class="card">',
                render_head(block["head"], accent_classes[index % len(accent_classes)]),
                '<div class="arms-row">',
            ]
            pill_classes = ["arm-pill-purple", "arm-pill-pink", "arm-pill-teal"]
            for number, arm in enumerate(block["arms"]):
                letter = chr(ord("A") + number)
                parts.append(
                    '<div class="arm-card"><div class="arm-head">'
                    f'<span class="arm-pill {pill_classes[number]}">'
                    f'{emit("ARM " + letter)}</span>'
                    f'<span class="arm-name">{emit(arm["title"])}</span></div>'
                    f'<div class="arm-desc">{emit(arm["text"])}</div></div>'
                )
            parts.append("</div></div>")
            return "".join(parts)
        parts = [
            '<div class="card dashed">',
            render_head(block["head"], "dot-green"),
            '<div class="step4-grid">',
        ]
        for number, cell in enumerate(block["cells"], 1):
            cell_title = emit(f"{number} · {cell['title']}", upper=True)
            parts.append(
                '<div class="step4-box">'
                f'<div class="step4-title">{cell_title}</div>'
                f'<div class="step4-body">{emit(cell["text"])}</div></div>'
            )
        parts.append("</div></div>")
        return "".join(parts)

    fmt = s.get("format", "blueprint")
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8" />',
        f"<title>{esc(s['title'])}</title>",
        "<style>",
        CSS,
        "</style>",
        "</head>",
        "<body>",
        '<div class="frame">',
        '<div class="sheet">',
    ]
    if fmt == "blueprint":
        parts.append('<div class="hero-band">')
        parts.append(render_top_meta())
        if "diagram" in s:
            parts.append(render_diagram(s["diagram"]))
        parts.extend(
            [
                '<div class="hero-copy">',
                f'<div class="hero-title">{emit(s["title"])}</div>',
                f'<div class="hero-sub">{emit(s["subtitle"])}</div>',
            ]
        )
        if "credit" in s:
            parts.append(f'<div class="hero-credit">{emit(s["credit"])}</div>')
        parts.extend(
            [
                '<div class="hero-pills">',
                f'<div class="pill-dark">{emit(s["pills"]["dark"])}</div>',
                f'<div class="pill-light">{emit(s["pills"]["light"])}</div>',
                "</div>",
                "</div>",
                "</div>",
                '<div class="body-section">',
            ]
        )
        anchor = s["anchor_card"]
        parts.append(
            '<div class="card dark"><div class="card-head"><div class="card-head-left">'
            f'<span class="step-pill">{emit(anchor["pill"], upper=True)}</span>'
            f'<span class="card-label">{emit(anchor["label"], upper=True)}</span>'
            "</div>"
            f'<span class="card-tag">{emit(anchor["tag"], upper=True)}</span>'
            "</div>"
            f'<div class="mission-text">{emit(anchor["text"])}</div>'
        )
        if "note" in anchor:
            parts.append(f'<div class="mission-note">{emit(anchor["note"])}</div>')
        parts.append("</div>")
        for index, block in enumerate(s["sections"]):
            parts.append(render_block(block, index))
        parts.append("</div>")
    elif fmt == "prompt_split":
        parts.append(render_compact_header())
        parts.append('<div class="body-section">')
        parts.append(render_prompt_window(s["prompt"]))
        parts.append('<div class="split-grid">')
        parts.append(render_split_card(s["left_col"]))
        parts.append(render_split_card(s["right_col"]))
        parts.append("</div></div>")
    elif fmt == "prompt_window":
        parts.append(render_compact_header())
        parts.append('<div class="body-section">')
        parts.append(render_prompt_window(s["prompt"]))
        strip_cls = f"run-strip run-strip-{len(s['steps'])}" if len(s["steps"]) in (2, 4) else "run-strip"
        parts.append(f'<div class="{strip_cls}">')
        for idx, step in enumerate(s["steps"], 1):
            parts.append(
                '<div class="run-box">'
                f'<div class="run-num">{emit(f"0{idx} · RUN CHECK", upper=True)}</div>'
                f'<div class="run-title">{emit(step["title"])}</div>'
                f'<div class="run-body">{emit(step["text"])}</div>'
                "</div>"
            )
        parts.append("</div></div>")
    elif fmt == "concept_hero":
        parts.append('<div class="hero-banner-body">')
        parts.append(render_top_meta())
        parts.append(f'<div class="banner-title">{emit(s["title"])}</div>')
        parts.append(f'<div class="banner-sub">{emit(s["subtitle"])}</div>')
        if "diagram" in s:
            parts.append(render_diagram(s["diagram"]))
        parts.append('<div class="banner-pills">')
        for idx, pill in enumerate(s["pills"]):
            cls = "pill-dark" if idx == 0 else "pill-light"
            parts.append(f'<div class="{cls}">{emit(pill)}</div>')
        parts.append("</div>")
        if "callout" in s:
            parts.append(
                '<div class="banner-callout">'
                f'<span class="step-pill" style="background:#FFFFFF;color:#111111">{emit(s["callout"]["pill"], upper=True)}</span>'
                f'<div class="banner-callout-text">{emit(s["callout"]["text"])}</div>'
                "</div>"
            )
        parts.append("</div>")
    elif fmt == "checklist_table":
        parts.append(render_compact_header())
        parts.append('<div class="body-section">')
        if "rows" in s:
            parts.append('<div class="rule-table">')
            for row in s["rows"]:
                parts.append(
                    '<div class="rule-row">'
                    f'<div class="rule-left">{emit(row["left"])}</div>'
                    '<div class="rule-arrow">-&gt;</div>'
                    f'<div class="rule-right">{emit(row["right"])}</div>'
                    "</div>"
                )
            parts.append("</div>")
        else:
            parts.append('<div class="split-grid">')
            parts.append(render_split_card(s["left_col"]))
            parts.append(render_split_card(s["right_col"]))
            parts.append("</div>")
        parts.append("</div>")
    elif fmt == "schedule_grid":
        parts.append(render_compact_header())
        parts.append('<div class="body-section">')
        col_count = len(s["columns"])
        parts.append(f'<div class="sched-grid" style="grid-template-columns: repeat({col_count}, 1fr);">')
        for col in s["columns"]:
            parts.append(
                '<div class="sched-col">'
                f'<div class="sched-day">{emit(col["day"], upper=True)}</div>'
            )
            for item in col["items"]:
                parts.append(f'<div class="sched-item">{emit(item)}</div>')
            parts.append("</div>")
        parts.append("</div>")
        if "summary" in s:
            parts.append(f'<div class="sched-summary">{emit(s["summary"])}</div>')
        parts.append("</div>")
    elif fmt == "reference_index":
        parts.append(render_compact_header())
        parts.append('<div class="body-section">')
        col_count = len(s["columns"])
        parts.append(f'<div class="index-grid" style="grid-template-columns: repeat({col_count}, 1fr);">')
        for col_idx, col in enumerate(s["columns"]):
            parts.append('<div class="index-col">')
            if col_idx == 0 and "anchor" in s:
                anc = s["anchor"]
                parts.append(
                    '<div class="index-anchor">'
                    f'<span class="step-pill" style="background:#FFFFFF;color:#111111">{emit(anc["pill"], upper=True)}</span>'
                    f'<div class="index-anchor-title">{emit(anc["title"])}</div>'
                    f'<div class="index-anchor-body">{emit(anc["text"])}</div>'
                    "</div>"
                )
            for grp in col:
                parts.append(
                    '<div class="index-group">'
                    f'<div class="index-group-title">{emit(grp["title"], upper=True)}</div>'
                )
                for entry in grp["entries"]:
                    parts.append(
                        '<div class="index-entry">'
                        f'<div class="index-cmd">{emit(entry["cmd"])}</div>'
                        f'<div class="index-desc">{emit(entry["desc"])}</div>'
                        "</div>"
                    )
                parts.append("</div>")
            parts.append("</div>")
        parts.append("</div></div>")
    elif fmt == "cover_slide":
        parts.append('<div class="cover-body">')
        parts.append(render_top_meta())
        parts.append('<div class="cover-main">')
        parts.append(f'<div class="cover-title">{emit(s["title"])}</div>')
        parts.append(f'<div class="cover-sub">{emit(s["subtitle"])}</div>')
        if "pills" in s:
            parts.append('<div class="banner-pills" style="margin-top:24px;">')
            for idx, pill in enumerate(s["pills"]):
                cls = "pill-dark" if idx == 0 else "pill-light"
                parts.append(f'<div class="{cls}">{emit(pill)}</div>')
            parts.append("</div>")
        parts.append("</div>")
        parts.append('<div class="cover-index">')
        for item in s["index_items"]:
            parts.append(f'<div class="cover-index-item">{emit(item)}</div>')
        parts.append("</div></div>")

    parts.extend(
        [
            '<div class="sheet-footer">',
            f'<span class="footer-left">{emit(s["source_footer"]) if s["source_footer"] else ""}</span>',
            f'<span class="footer-right">{emit(s["sheet_type"].upper() + " · @ALI_HOMSI")}</span>',
            "</div>",
            "</div>",
            '<div class="handle-pill">',
            '<svg width="20" height="20" viewBox="0 0 24 24" '
            'xmlns="http://www.w3.org/2000/svg">',
            '<circle cx="12" cy="12" r="11" fill="#2A2A2D"/>',
            '<rect x="8" y="8" width="2.5" height="6.5" rx="1.25" fill="#FFFFFF" '
            'transform="rotate(14 9.25 11.25)"/>',
            '<rect x="13.2" y="8" width="2.5" height="6.5" rx="1.25" fill="#FFFFFF" '
            'transform="rotate(14 14.45 11.25)"/>',
            "</svg>",
            f"<span>{emit('@Ali_Homsi')}</span>",
            "</div>",
            "</div>",
            "</body>",
            "</html>",
        ]
    )
    return "".join(parts), "\n".join(texts)


def build_html(spec):
    return _build_html(validate_spec(spec))


def _validate_clean_markup(markup):
    if re.search(r"<script\b", markup, flags=re.I):
        raise RenderError("sheet HTML must not contain script tags")
    if MEASURE_SCRIPT_URI_RE.search(markup):
        raise RenderError("sheet HTML must not contain script URIs")
    if MEASURE_EXTERNAL_RESOURCE_RE.search(markup):
        raise RenderError("sheet HTML must not reference external resources")
    tag_re = re.compile(r"<(?:\"[^\"]*\"|'[^']*'|[^>])*>")
    for match in tag_re.finditer(markup):
        if MEASURE_EVENT_HANDLER_RE.search(match.group(0)):
            raise RenderError(
                "sheet HTML must not contain inline event handlers"
            )


def _inject_measure_script(markup):
    marker = "</body>"
    if marker not in markup:
        raise RenderError("sheet HTML is missing a closing body tag")
    _validate_clean_markup(markup)
    head_match = re.search(r"<head\b[^>]*>", markup, flags=re.I)
    if head_match:
        pos = head_match.end()
        markup = markup[:pos] + MEASURE_CSP_META + markup[pos:]
    else:
        html_match = re.search(r"<html\b[^>]*>", markup, flags=re.I)
        if html_match:
            pos = html_match.end()
            markup = markup[:pos] + MEASURE_CSP_META + markup[pos:]
        else:
            markup = MEASURE_CSP_META + markup
    injected = MEASURE_MARKER + MEASURE_SCRIPT + marker
    return markup.replace(marker, injected, 1)


def _chrome_argv(profile_dir, window_height, extra, uri):
    return [
        CHROME,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        "--virtual-time-budget=5000",
        f"--window-size=1060,{window_height}",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        *extra,
        uri,
    ]


def _short_tempdir(prefix):
    base = tempfile.gettempdir()
    if len(base) > 40 and os.path.isdir("/tmp") and os.access("/tmp", os.W_OK):
        return tempfile.TemporaryDirectory(prefix=prefix, dir="/tmp")
    return tempfile.TemporaryDirectory(prefix=prefix)


def _run_chrome(argv, runner):
    try:
        if runner is None:
            env = None
            if len(os.environ.get("TMPDIR", "")) > 40 and os.path.isdir("/tmp") and os.access("/tmp", os.W_OK):
                env = dict(os.environ)
                env["TMPDIR"] = "/tmp"
            proc = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=CHROME_TIMEOUT_S,
                env=env,
            )
        else:
            proc = runner(argv, timeout=CHROME_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise RenderError("google-chrome timed out") from None
    except FileNotFoundError:
        raise RenderError(f"google-chrome binary not found at {CHROME}") from None
    except OSError:
        raise RenderError("google-chrome could not start") from None
    rc = getattr(proc, "returncode", None)
    if rc != 0:
        raise RenderError(f"google-chrome exited with status {rc}")
    raw = getattr(proc, "stdout", "") or ""
    if isinstance(raw, bytes):
        return raw.decode("utf-8", errors="replace")
    return str(raw)


def _parse_measurement(dom):
    html_tag = re.search(r"<html\b([^>]*)>", dom, flags=re.I)
    if not html_tag:
        raise RenderError("missing root html element from google-chrome")
    attrs = html_tag.group(1)
    height_match = re.search(r'\bdata-sheet-height\s*=\s*"([^"]*)"', attrs)
    overflow_match = re.search(r'\bdata-sheet-overflow\s*=\s*"([^"]*)"', attrs)
    if not height_match or not overflow_match:
        raise RenderError("missing measurement attributes from google-chrome")
    overflow = overflow_match.group(1)
    if overflow not in ("0", "1"):
        raise RenderError("missing or invalid overflow measurement")
    if overflow == "1":
        raise RenderError("sheet overflows horizontally; wrap or shorten copy")
    raw_height = height_match.group(1)
    if not re.fullmatch(r"[0-9]+", raw_height):
        raise RenderError("invalid measured height")
    height = int(raw_height)
    if not (MIN_SHEET_HEIGHT <= height <= MAX_SHEET_HEIGHT):
        raise RenderError("invalid measured height")
    return height


def measure_height(html_path, *, runner=None):
    html_path = Path(html_path)
    if not html_path.is_file():
        raise RenderError(f"sheet HTML not found: {html_path}")
    try:
        markup = html_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raise RenderError("cannot read sheet HTML") from None
    _validate_clean_markup(markup)
    markup = _inject_measure_script(markup)
    with _short_tempdir("sheet-measure-") as workdir:
        work = Path(workdir)
        temp_html = work / "measure.html"
        try:
            temp_html.write_text(markup, encoding="utf-8")
        except OSError:
            raise RenderError("cannot stage measurement HTML") from None
        profile = work / "profile"
        argv = _chrome_argv(
            profile, 2000, ["--dump-dom"], temp_html.resolve().as_uri()
        )
        return _parse_measurement(_run_chrome(argv, runner))


def _png_dims(data):
    if len(data) < 33:
        return None
    if data[:8] != PNG_SIGNATURE:
        return None
    if data[8:12] != b"\x00\x00\x00\x0d" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


PNG_COLOR_BIT_DEPTHS = {
    0: (1, 2, 4, 8, 16),
    2: (8, 16),
    3: (1, 2, 4, 8),
    4: (8, 16),
    6: (8, 16),
}
PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
PNG_CRITICAL = {b"IHDR", b"PLTE", b"IDAT", b"IEND"}


PNG_ADAM7_PASSES = (
    (0, 0, 8, 8),
    (4, 0, 8, 8),
    (0, 4, 4, 8),
    (2, 0, 4, 4),
    (0, 2, 2, 4),
    (1, 0, 2, 2),
    (0, 1, 1, 2),
)


def _png_filter_ranges(width, height, color_type, bit_depth, interlace):
    bits_per_pixel = PNG_CHANNELS[color_type] * bit_depth
    passes = PNG_ADAM7_PASSES if interlace else ((0, 0, 1, 1),)
    pos = 0
    for x0, y0, dx, dy in passes:
        if width <= x0 or height <= y0:
            continue
        pass_width = (width - x0 + dx - 1) // dx
        pass_height = (height - y0 + dy - 1) // dy
        row_size = 1 + (pass_width * bits_per_pixel + 7) // 8
        end = pos + row_size * pass_height
        yield range(pos, end, row_size)
        pos = end


def _png_idat_slices(view, pos, end):
    # The parser already checked every chunk in this consecutive IDAT span.
    while pos < end:
        (length,) = struct.unpack_from(">I", view, pos)
        body_start = pos + 8
        body_end = body_start + length
        for offset in range(body_start, body_end, PNG_INFLATE_SLICE):
            yield view[offset:min(offset + PNG_INFLATE_SLICE, body_end)]
        pos = body_end + 4


def _png_validate_idat(parts, filter_ranges):
    # The last pass ends immediately after the final row's pixel data.
    if not filter_ranges or filter_ranges[-1].stop > MAX_PNG_RAW_BYTES:
        raise RenderError("PNG image data is too large")
    expected_raw = filter_ranges[-1].stop
    filters = (offset for pass_filters in filter_ranges for offset in pass_filters)
    next_filter = next(filters, expected_raw)
    output_pos = 0
    decomp = zlib.decompressobj()
    part = next(parts, None)
    while part is not None:
        # Leave room to detect a single surplus byte and to consume the trailer.
        limit = min(PNG_INFLATE_SLICE, expected_raw - output_pos + 1)
        try:
            raw = decomp.decompress(part, limit)
        except zlib.error:
            raise RenderError("invalid PNG compressed image data") from None
        if decomp.eof and (
            decomp.unused_data
            or decomp.unconsumed_tail
            or next(parts, None) is not None
        ):
            raise RenderError("trailing data in PNG compressed image data")
        output_end = output_pos + len(raw)
        if output_end > expected_raw:
            raise RenderError("invalid PNG image data size")
        while next_filter < output_end:
            filter_byte = raw[next_filter - output_pos]
            if filter_byte > 4:
                raise RenderError(f"invalid PNG filter byte: {filter_byte}")
            next_filter = next(filters, expected_raw)
        output_pos = output_end
        if decomp.eof:
            break
        part = decomp.unconsumed_tail
        # A full output slice can leave pending output even with no input tail.
        if not part and len(raw) < limit:
            part = next(parts, None)
    if not decomp.eof:
        raise RenderError("truncated PNG compressed image data")
    if output_pos != expected_raw:
        raise RenderError("invalid PNG image data size")


def _parse_png(data):
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        raise RenderError("invalid PNG signature")
    view = memoryview(data)
    pos = 8
    width = png_height = None
    color_type = bit_depth = interlace = None
    saw_ihdr = saw_iend = saw_plte = False
    idat_start = idat_end = None
    while pos < len(data):
        if pos + 12 > len(data):
            raise RenderError("truncated PNG chunk")
        (length,) = struct.unpack_from(">I", view, pos)
        tag = data[pos + 4:pos + 8]
        body_start = pos + 8
        body_end = body_start + length
        if body_end + 4 > len(data):
            raise RenderError("truncated PNG chunk")
        body = view[body_start:body_end]
        (crc,) = struct.unpack_from(">I", view, body_end)
        if crc != zlib.crc32(body, zlib.crc32(tag)):
            raise RenderError("invalid PNG chunk CRC")
        if not saw_ihdr:
            if tag != b"IHDR" or length != 13:
                raise RenderError("invalid PNG IHDR chunk")
            (
                width,
                png_height,
                bit_depth,
                color_type,
                compression,
                filter_method,
                interlace,
            ) = struct.unpack(">IIBBBBB", body)
            if width == 0 or png_height == 0:
                raise RenderError("invalid PNG dimensions")
            if width > MAX_PNG_DIMENSION or png_height > MAX_PNG_DIMENSION:
                raise RenderError("invalid PNG dimensions")
            if color_type not in PNG_COLOR_BIT_DEPTHS:
                raise RenderError("invalid PNG color type")
            if bit_depth not in PNG_COLOR_BIT_DEPTHS[color_type]:
                raise RenderError("invalid PNG bit depth for color type")
            if compression != 0 or filter_method != 0 or interlace not in (0, 1):
                raise RenderError("invalid PNG IHDR fields")
            saw_ihdr = True
        else:
            if tag == b"IHDR":
                raise RenderError("duplicate PNG IHDR chunk")
            if (tag[0] & 0x20) == 0 and tag not in PNG_CRITICAL:
                raise RenderError(f"unknown critical PNG chunk: {tag!r}")
            if tag == b"PLTE":
                if saw_plte or idat_start is not None:
                    raise RenderError("invalid PNG PLTE chunk")
                if length == 0 or length % 3 != 0 or length > 768:
                    raise RenderError("invalid PNG PLTE chunk")
                if color_type in (0, 4):
                    raise RenderError("invalid PNG PLTE chunk")
                entries = length // 3
                if entries < 1 or entries > 256:
                    raise RenderError("invalid PNG PLTE chunk")
                if color_type == 3 and entries > (1 << bit_depth):
                    raise RenderError("PNG palette has too many entries")
                saw_plte = True
            elif tag == b"IDAT":
                if length == 0:
                    raise RenderError("empty PNG IDAT chunk")
                if idat_start is None:
                    idat_start = pos
                elif pos != idat_end:
                    raise RenderError("nonconsecutive PNG IDAT chunks")
                if color_type == 3 and not saw_plte:
                    raise RenderError("PNG palette image is missing PLTE")
                idat_end = body_end + 4
            elif tag == b"IEND":
                if length != 0:
                    raise RenderError("invalid PNG IEND chunk")
                saw_iend = True
                pos = body_end + 4
                break
        pos = body_end + 4
    if not saw_ihdr or idat_start is None or not saw_iend:
        raise RenderError("PNG is missing required chunks")
    if color_type == 3 and not saw_plte:
        raise RenderError("PNG palette image is missing PLTE")
    if pos != len(data):
        raise RenderError("trailing data after PNG IEND chunk")
    filter_ranges = tuple(
        _png_filter_ranges(width, png_height, color_type, bit_depth, interlace)
    )
    _png_validate_idat(_png_idat_slices(view, idat_start, idat_end), filter_ranges)
    return width, png_height


def _validate_png(path, height):
    try:
        data = path.read_bytes()
    except OSError:
        raise RenderError("google-chrome did not write a screenshot PNG") from None
    width, png_height = _parse_png(data)
    expected_height = 2 * height
    if width != EXPECTED_PNG_WIDTH or png_height != expected_height:
        raise RenderError(
            f"invalid PNG size {width}x{png_height}, expected "
            f"{EXPECTED_PNG_WIDTH}x{expected_height}"
        )
    if width < MIN_IMAGE_SIDE or png_height < MIN_IMAGE_SIDE:
        raise RenderError("rendered PNG is below the 600px minimum side")
    return width, png_height, data


def _canon(path):
    return Path(os.path.realpath(os.path.abspath(str(path))))


def _default_meta_path(out, spec_path=None):
    try:
        candidate = out.with_suffix(".json")
    except ValueError:
        raise OutputError(f"cannot derive a sidecar path for {out}") from None
    if candidate == out:
        raise OutputError(f"sidecar path collides with output: {out}")
    if spec_path is not None and (
        _canon(candidate) == _canon(spec_path)
        or _same_file_id(candidate, spec_path)
    ):
        candidate = out.with_suffix(".meta.json")
    return candidate


def _is_within(path, base):
    child = _canon(path)
    root = _canon(base)
    return child == root or root in child.parents


def _check_no_symlinks(path, name):
    p = Path(os.path.abspath(str(path)))
    for part in reversed([p] + list(p.parents)):
        if part.is_symlink():
            raise OutputError(f"{name} must not traverse a symlink: {part}")


def _file_id(path):
    try:
        st = os.stat(path, follow_symlinks=False)
    except FileNotFoundError:
        return None
    except OSError:
        raise OutputError(f"cannot stat path: {path}") from None
    return (st.st_dev, st.st_ino)


def _read_all_fd(fd):
    chunks = []
    while True:
        chunk = os.read(fd, 1024 * 1024)
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks)


def _fingerprint_from_fd(fd, raw_bytes):
    st = os.fstat(fd)
    return (
        st.st_dev,
        st.st_ino,
        st.st_size,
        st.st_mtime_ns,
        hashlib.sha256(raw_bytes).hexdigest(),
    )


def _read_regular_with_fingerprint(path):
    try:
        fd = os.open(
            path,
            os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0),
        )
    except FileNotFoundError:
        return None
    except OSError:
        raise RenderError(f"cannot open regular file: {path}") from None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise RenderError(f"path is not a regular file: {path}")
        raw_bytes = _read_all_fd(fd)
        fingerprint = _fingerprint_from_fd(fd, raw_bytes)
    except OSError:
        raise RenderError(f"cannot read regular file: {path}") from None
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
    return raw_bytes, fingerprint


def _file_fingerprint(path):
    if path is None:
        return None
    result = _read_regular_with_fingerprint(path)
    if result is None:
        return None
    return result[1]


def _same_file_id(first, second):
    first_id = _file_id(first)
    if first_id is None:
        return False
    return first_id == _file_id(second)


def _resolve_path(path, name, *, allow_external=False, input_path=False):
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    p = Path(os.path.abspath(str(p)))
    _check_no_symlinks(p, name)
    if not input_path and not allow_external:
        if not (_is_within(p, NOTES_DIR) or _is_within(p, STATE_DIR)):
            raise OutputError(
                f"{name} must be inside notes/ or state/: {p}"
            )
    return p


def _mode_for(path):
    return 0o600 if _is_within(path, STATE_DIR) else 0o644


def _check_output_paths(
    out, html_out, meta_out, spec_path=None, *, allow_external=False
):
    entries = [("out", out)]
    if html_out is not None:
        entries.append(("html_out", html_out))
    if meta_out is not None:
        entries.append(("meta_out", meta_out))
    resolved = {}
    seen = {}
    seen_ids = {}
    for name, path in entries:
        path = _resolve_path(path, name, allow_external=allow_external)
        if path.exists() and path.is_dir():
            raise OutputError(f"{name} is a directory: {path}")
        canon = _canon(path)
        if canon in seen:
            raise OutputError(f"{name} collides with {seen[canon]}: {path}")
        seen[canon] = name
        file_id = _file_id(path)
        if file_id is not None:
            if file_id in seen_ids:
                raise OutputError(
                    f"{name} is a hard link to {seen_ids[file_id]}: {path}"
                )
            seen_ids[file_id] = name
        resolved[name] = path
    if spec_path is not None:
        spec_resolved = _resolve_path(
            spec_path, "spec", allow_external=True, input_path=True
        )
        canon_spec = _canon(spec_resolved)
        if canon_spec in seen:
            raise OutputError(
                f"{seen[canon_spec]} collides with input spec: {spec_path}"
            )
        spec_id = _file_id(spec_resolved)
        if spec_id is not None and spec_id in seen_ids:
            raise OutputError(
                f"{seen_ids[spec_id]} is a hard link to input spec: {spec_path}"
            )
    return resolved


def _open_pinned_dir(path):
    components = Path(os.path.abspath(str(path))).parts
    if not components or components[0] != os.sep:
        raise OutputError(f"path must be absolute: {path}")
    fd = os.open(os.sep, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in components[1:]:
            try:
                child = os.open(
                    part,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=fd,
                )
            except FileNotFoundError:
                try:
                    os.mkdir(part, 0o755, dir_fd=fd)
                except FileExistsError:
                    pass
                except OSError:
                    raise OutputError(
                        f"cannot create directory component: {part}"
                    ) from None
                try:
                    child = os.open(
                        part,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=fd,
                    )
                except OSError:
                    raise OutputError(
                        f"directory component is not a real directory: {part}"
                    ) from None
            except OSError:
                raise OutputError(
                    f"path traverses a symlink or non-directory: {part}"
                ) from None
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        raise


def _open_parent(path):
    p = Path(os.path.abspath(str(path)))
    name = p.name
    if not name or name in (".", ".."):
        raise OutputError(f"invalid output path: {path}")
    return _open_pinned_dir(p.parent), name


def _dest_identity(dfd, name):
    try:
        st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    except OSError:
        raise RenderError(
            f"cannot inspect output destination: {name}"
        ) from None
    if not stat.S_ISREG(st.st_mode):
        raise RenderError(f"output destination is not a regular file: {name}")
    return (st.st_dev, st.st_ino)


def _stage_write_dir(dfd, name, data, mode):
    tmp_name = None
    fd = None
    for _ in range(16):
        candidate = f".{name}.{os.getpid()}.{os.urandom(6).hex()}.tmp"
        try:
            fd = os.open(
                candidate,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                mode,
                dir_fd=dfd,
            )
            tmp_name = candidate
            break
        except FileExistsError:
            continue
        except OSError:
            raise RenderError(f"cannot stage output: {name}") from None
    if fd is None or tmp_name is None:
        raise RenderError(f"cannot stage output: {name}")
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            if written <= 0:
                raise OSError("short write")
            view = view[written:]
        os.fchmod(fd, mode)
        os.fsync(fd)
    except OSError:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(tmp_name, dir_fd=dfd)
        except OSError:
            pass
        raise RenderError(f"cannot stage output: {name}") from None
    try:
        os.close(fd)
    except OSError:
        try:
            os.unlink(tmp_name, dir_fd=dfd)
        except OSError:
            pass
        raise RenderError(f"cannot stage output: {name}") from None
    return tmp_name


def _acquire_locks(canon_paths, allow_external):
    specs = []
    seen = set()
    for canon in canon_paths:
        digest = hashlib.sha256(os.fsencode(str(canon))).hexdigest()[:24]
        inside = (not allow_external) and (
            _is_within(canon, STATE_DIR) or _is_within(canon, NOTES_DIR)
        )
        if inside:
            base_dir = STATE_DIR / "locks"
            lock_name = f"{digest}.lock"
        else:
            base_dir = Path(canon).parent
            lock_name = f".sheet_renderer.{digest}.lock"
        key = (str(base_dir), lock_name)
        if key not in seen:
            seen.add(key)
            specs.append(key)
    specs.sort()
    fds = []
    lock_ids = set()
    try:
        for base_dir, lock_name in specs:
            dfd = _open_pinned_dir(base_dir)
            try:
                try:
                    lfd = os.open(
                        lock_name,
                        os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW,
                        0o600,
                        dir_fd=dfd,
                    )
                except OSError:
                    raise RenderError(
                        f"cannot open lock file: {lock_name}"
                    ) from None
            finally:
                try:
                    os.close(dfd)
                except OSError:
                    pass
            try:
                try:
                    st = os.fstat(lfd)
                except OSError:
                    raise RenderError(
                        f"cannot inspect lock file: {lock_name}"
                    ) from None
                if not stat.S_ISREG(st.st_mode):
                    raise RenderError(
                        f"lock file is not a regular file: {lock_name}"
                    )
                if st.st_nlink != 1:
                    raise RenderError(
                        f"lock file has multiple hard links: {lock_name}"
                    )
                lock_id = (st.st_dev, st.st_ino)
                if lock_id in lock_ids:
                    raise RenderError(
                        f"duplicate lock file identity: {lock_name}"
                    )
            except BaseException:
                try:
                    os.close(lfd)
                except OSError:
                    pass
                raise
            try:
                fcntl.flock(lfd, fcntl.LOCK_EX)
            except OSError:
                try:
                    os.close(lfd)
                except OSError:
                    pass
                raise RenderError(
                    f"cannot lock destination: {lock_name}"
                ) from None
            lock_ids.add(lock_id)
            fds.append(lfd)
    except BaseException:
        for lfd in reversed(fds):
            try:
                os.close(lfd)
            except OSError:
                pass
        raise
    return fds


def _release_locks(fds):
    for lfd in reversed(fds):
        try:
            os.close(lfd)
        except OSError:
            pass


def _verify_spec_fingerprints(spec_resolved, spec_fp, design_fp):
    restat_fp = None
    if spec_resolved is not None:
        try:
            restat_fp = _file_fingerprint(spec_resolved)
        except RenderError:
            restat_fp = None
        if restat_fp is None or restat_fp != spec_fp:
            raise RenderError(
                f"input spec changed during render: {spec_resolved}"
            )
    try:
        current_design_fp = _file_fingerprint(DESIGN_SPEC_PATH)
    except RenderError:
        raise RenderError(
            f"design spec changed during render: {DESIGN_SPEC_PATH}"
        ) from None
    if current_design_fp is None:
        raise RenderError(f"design spec missing: {DESIGN_SPEC_PATH}")
    if current_design_fp != design_fp:
        raise RenderError(
            f"design spec changed during render: {DESIGN_SPEC_PATH}"
        )
    return restat_fp


def render(
    spec,
    out,
    *,
    html_out=None,
    meta_out=None,
    spec_path=None,
    spec_fingerprint=None,
    runner=None,
    allow_external=False,
):
    normalized = validate_spec(spec)
    spec_canon = None
    spec_id = None
    spec_resolved = None
    spec_fp = None
    if spec_path is not None:
        spec_resolved = _resolve_path(
            spec_path, "spec", allow_external=True, input_path=True
        )
        spec_canon = _canon(spec_resolved)
        if spec_fingerprint is None:
            spec_fp = _file_fingerprint(spec_resolved)
            if spec_fp is None:
                raise RenderError(f"input spec not found: {spec_resolved}")
        else:
            spec_fp = tuple(spec_fingerprint)
            if len(spec_fp) != 5:
                raise RenderError(
                    f"invalid spec fingerprint: {spec_resolved}"
                )
        spec_id = (spec_fp[0], spec_fp[1])
    design_fp = _file_fingerprint(DESIGN_SPEC_PATH)
    if design_fp is None:
        raise RenderError(f"design spec missing: {DESIGN_SPEC_PATH}")
    markup, plain_text = _build_html(normalized)
    out = _resolve_path(out, "out", allow_external=allow_external)
    if html_out is not None:
        html_out = _resolve_path(
            html_out, "html_out", allow_external=allow_external
        )
    if meta_out is None:
        meta_out = _default_meta_path(out)
    meta_out = _resolve_path(meta_out, "meta_out", allow_external=allow_external)
    _check_output_paths(
        out, html_out, meta_out, allow_external=allow_external
    )
    with _short_tempdir("sheet-render-") as work:
        work_path = Path(work)
        measure_html = work_path / "measure.html"
        temp_html = work_path / "sheet.html"
        try:
            measure_html.write_text(markup, encoding="utf-8")
            temp_html.write_text(
                _inject_measure_script(markup), encoding="utf-8"
            )
        except (OSError, UnicodeEncodeError):
            raise RenderError("cannot stage render HTML") from None
        height = measure_height(measure_html, runner=runner)
        temp_png = work_path / "screenshot.png"
        profile = work_path / "profile"
        argv = _chrome_argv(
            profile,
            height,
            [f"--screenshot={temp_png.resolve()}"],
            temp_html.resolve().as_uri(),
        )
        _run_chrome(argv, runner)
        if not temp_png.is_file():
            raise RenderError("google-chrome did not write a screenshot PNG")
        width, png_height, png_data = _validate_png(temp_png, height)
        meta = {
            "image_path": str(out.resolve()),
            "image_text": plain_text,
            "alt": normalized["alt"],
            "source_line": normalized["source_footer"],
            "width": width,
            "height": png_height,
        }
        meta_bytes = (
            json.dumps(meta, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        ).encode("utf-8")
        lock_paths = [_canon(out), _canon(meta_out)]
        if html_out is not None:
            lock_paths.append(_canon(html_out))
        lock_fds = _acquire_locks(lock_paths, allow_external)
        fds_to_close = []
        staged = []
        try:
            restat_fp = _verify_spec_fingerprints(
                spec_resolved, spec_fp, design_fp
            )
            if restat_fp is not None:
                spec_id = (restat_fp[0], restat_fp[1])
                spec_canon = _canon(spec_resolved)
            out_df, out_name = _open_parent(out)
            fds_to_close.append(out_df)
            meta_df, meta_name = _open_parent(meta_out)
            fds_to_close.append(meta_df)
            html_pair = None
            if html_out is not None:
                html_df, html_name = _open_parent(html_out)
                fds_to_close.append(html_df)
                html_pair = (html_df, html_name)
            dests = [("out", out_df, out_name), ("meta_out", meta_df, meta_name)]
            if html_pair is not None:
                dests.insert(1, ("html_out", html_pair[0], html_pair[1]))
            if spec_canon is not None:
                for label, path in (
                    ("out", out),
                    ("meta_out", meta_out),
                    ("html_out", html_out),
                ):
                    if path is not None and _canon(path) == spec_canon:
                        raise RenderError(
                            f"{label} is the input spec: {path}"
                        )
            seen_ids = {}
            if spec_id is not None:
                seen_ids[spec_id] = "input spec"
            for label, dfd, fname in dests:
                fid = _dest_identity(dfd, fname)
                if fid is not None:
                    if fid in seen_ids:
                        raise RenderError(
                            f"{label} is a hard link to {seen_ids[fid]}: {fname}"
                        )
                    seen_ids[fid] = label
            staged_png = _stage_write_dir(
                out_df, out_name, png_data, _mode_for(out)
            )
            staged.append((out_df, staged_png))
            staged_html = None
            if html_pair is not None:
                staged_html = _stage_write_dir(
                    html_pair[0],
                    html_pair[1],
                    markup.encode("utf-8"),
                    _mode_for(html_out),
                )
                staged.append((html_pair[0], staged_html))
            staged_meta = _stage_write_dir(
                meta_df, meta_name, meta_bytes, _mode_for(meta_out)
            )
            staged.append((meta_df, staged_meta))
            _verify_spec_fingerprints(spec_resolved, spec_fp, design_fp)
            try:
                os.unlink(meta_name, dir_fd=meta_df)
            except FileNotFoundError:
                pass
            except OSError:
                raise RenderError(
                    f"cannot invalidate previous metadata: {meta_out}"
                ) from None
            try:
                os.replace(
                    staged_png,
                    out_name,
                    src_dir_fd=out_df,
                    dst_dir_fd=out_df,
                )
            except OSError:
                raise RenderError(f"cannot publish output: {out}") from None
            staged.remove((out_df, staged_png))
            if staged_html is not None:
                try:
                    os.replace(
                        staged_html,
                        html_pair[1],
                        src_dir_fd=html_pair[0],
                        dst_dir_fd=html_pair[0],
                    )
                except OSError:
                    raise RenderError(
                        f"cannot publish output: {html_out}"
                    ) from None
                staged.remove((html_pair[0], staged_html))
            try:
                os.replace(
                    staged_meta,
                    meta_name,
                    src_dir_fd=meta_df,
                    dst_dir_fd=meta_df,
                )
            except OSError:
                raise RenderError(f"cannot publish output: {meta_out}") from None
            staged.remove((meta_df, staged_meta))
        finally:
            for dfd, sname in staged:
                try:
                    os.unlink(sname, dir_fd=dfd)
                except OSError:
                    pass
            for dfd in reversed(fds_to_close):
                try:
                    os.close(dfd)
                except OSError:
                    pass
            _release_locks(lock_fds)
        return meta


def _reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def _reject_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"invalid JSON number: {value}")
    return number


def _parse_spec_bytes(raw_bytes):
    try:
        raw = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise SpecError("spec file is not valid UTF-8") from None
    try:
        spec = json.loads(
            raw,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise SpecError(f"invalid spec JSON: {exc}") from None
    if not isinstance(spec, dict):
        raise SpecError("spec JSON root must be an object")
    try:
        json.dumps(spec, ensure_ascii=False).encode("utf-8")
    except (UnicodeEncodeError, ValueError):
        raise SpecError("spec contains invalid Unicode escapes") from None
    return spec


def _load_spec_with_fingerprint(path):
    try:
        fd = os.open(
            path,
            os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0),
        )
    except OSError:
        raise SpecError(f"cannot read spec file: {path}") from None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise SpecError(f"spec file is not a regular file: {path}")
        raw_bytes = _read_all_fd(fd)
        spec_fp = _fingerprint_from_fd(fd, raw_bytes)
    except OSError:
        raise SpecError(f"cannot read spec file: {path}") from None
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
    spec = _parse_spec_bytes(raw_bytes)
    return spec, spec_fp


def _load_spec(path):
    spec, _ = _load_spec_with_fingerprint(path)
    return spec


def _build_parser():
    parser = argparse.ArgumentParser(prog="sheet_renderer.py", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    render_parser = sub.add_parser("render", allow_abbrev=False)
    render_parser.add_argument("spec")
    render_parser.add_argument("--out", required=True)
    render_parser.add_argument("--html-out", dest="html_out")
    render_parser.add_argument("--meta-out", dest="meta_out")
    return parser


def main(argv, *, runner=None, allow_external=False):
    if list(argv) == ["--selfcheck"]:
        return selfcheck()
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    try:
        spec_path = _resolve_path(
            args.spec, "spec", allow_external=True, input_path=True
        )
        out = _resolve_path(args.out, "out", allow_external=allow_external)
        html_out = (
            _resolve_path(
                args.html_out, "html_out", allow_external=allow_external
            )
            if args.html_out
            else None
        )
        if args.meta_out:
            meta_out = _resolve_path(
                args.meta_out, "meta_out", allow_external=allow_external
            )
        else:
            meta_out = _default_meta_path(out, spec_path)
            meta_out = _resolve_path(
                meta_out, "meta_out", allow_external=allow_external
            )
        spec, spec_fp = _load_spec_with_fingerprint(spec_path)
        validate_spec(spec)
        _check_output_paths(
            out,
            html_out,
            meta_out,
            spec_path=spec_path,
            allow_external=allow_external,
        )
        print("sheet_renderer: rendering sheet", file=sys.stderr)
        meta = render(
            spec,
            out,
            html_out=html_out,
            meta_out=meta_out,
            spec_path=spec_path,
            spec_fingerprint=spec_fp,
            runner=runner,
            allow_external=allow_external,
        )
    except (SpecError, OutputError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except RenderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(meta, ensure_ascii=False, sort_keys=True))
    return 0


def _write_fake_png(path, width, height):
    def chunk(tag, body):
        return (
            struct.pack(">I", len(body))
            + tag
            + body
            + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    row = b"\x00" + b"\x00" * (width * 3)
    idat = zlib.compress(row * height, 6)
    Path(path).write_bytes(
        PNG_SIGNATURE
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def _base_fixture():
    return {
        "eyebrow": "Prompt Sheet · Workflow Blueprint",
        "chips": ["Blind Ablation", "Work On Copies"],
        "title": "Audit Your Bot Rules",
        "subtitle": "4 steps · 3 blind arms · 1 scorecard",
        "credit": "adapted from Lauren Tan · @poteto",
        "pills": {"dark": "Start Here", "light": "Copy Prompt"},
        "diagram": [
            {
                "label": "Grok Bot",
                "sublabel": "saved skills",
                "mascot": {"shape": "circle", "color": "#111111"},
            },
            {
                "label": "Second Bot",
                "sublabel": "second label",
                "mascot": {"shape": "squircle", "color": "#8454F0"},
            },
            {"label": "Third Node", "sublabel": "plain tile"},
        ],
        "bot_subject": True,
        "anchor_card": {
            "pill": "Start Here",
            "label": "Core Mission",
            "tag": "Read First",
            "text": "Copy this prompt and run the full audit.",
            "note": "Keep copies intact.",
        },
        "sections": [
            {
                "type": "two_col_buckets_and_checklist",
                "left": {"pill": "Step 1", "label": "Collect", "tag": "First"},
                "right": {"pill": "Step 2", "label": "Prune", "tag": "Second"},
                "buckets": [
                    {"title": "Folder", "text": "Group by workflow."},
                    {"title": "Doc", "text": "Mark unused."},
                ],
                "checklist": ["Open the log.", "Delete dead prose."],
            },
            {
                "type": "steps_grid",
                "head": {"pill": "Step 3", "label": "Evaluate", "tag": "Blind"},
                "steps": [
                    {"title": "Prepare", "text": "Write tasks."},
                    {"title": "Grade", "text": "Score outputs."},
                ],
            },
            {
                "type": "three_arms",
                "head": {"pill": "Step 4", "label": "Run Arms", "tag": "Three"},
                "arms": [
                    {"title": "Full", "text": "Keep all."},
                    {"title": "Domain", "text": "Keep domain."},
                    {"title": "Minimal", "text": "Keep root."},
                ],
            },
            {
                "type": "scorecard_dashed",
                "head": {"pill": "Step 5", "label": "Score", "tag": "Final"},
                "cells": [
                    {"title": "Score", "text": "Median results."},
                    {"title": "Cut", "text": "Delete losers."},
                    {"title": "Harden", "text": "Add checks."},
                ],
            },
        ],
        "source_footer": "https://github.com/xai-org/x-algorithm/blob/main/Param.rs",
        "sheet_type": "Grok Bot Prompt Sheet",
        "alt": "Sheet explaining the audit workflow.",
    }


def selfcheck():
    failures = []

    def check(name, condition, detail=""):
        if not condition:
            failures.append(f"{name}{': ' + detail if detail else ''}")

    def expect_spec_error(name, spec):
        try:
            validate_spec(spec)
        except SpecError:
            check(name, True)
        else:
            check(name, False, "expected SpecError")

    class FakeRunner:
        def __init__(self, height=900, overflow="0", png_dims=(2120, 1800), write_png=True):
            self.height = height
            self.overflow = overflow
            self.png_dims = png_dims
            self.write_png = write_png
            self.calls = []

        def __call__(self, argv, timeout=None):
            self.calls.append(list(argv))
            if "--dump-dom" in argv:
                dom = "<html"
                if self.height is not None:
                    dom += f' data-sheet-height="{self.height}"'
                if self.overflow is not None:
                    dom += f' data-sheet-overflow="{self.overflow}"'
                dom += "><body></body></html>"
                return argparse.Namespace(returncode=0, stdout=dom, stderr="")
            shot = None
            for arg in argv:
                if arg.startswith("--screenshot="):
                    shot = arg.split("=", 1)[1]
            if shot is not None and self.write_png:
                dims = self.png_dims
                if dims is None:
                    Path(shot).write_bytes(b"not a png")
                else:
                    _write_fake_png(Path(shot), dims[0], dims[1])
            return argparse.Namespace(returncode=0, stdout="", stderr="")

    base = _base_fixture()
    normalized = validate_spec(base)
    markup, plain = build_html(base)
    check("alt explicit", normalized["alt"] == base["alt"])
    default_alt_spec = _base_fixture()
    default_alt_spec.pop("alt", None)
    default_alt_norm = validate_spec(default_alt_spec)
    check("alt default", default_alt_norm["alt"] == f"{base['title']}. {base['subtitle']}")
    check("doctype", markup.startswith("<!DOCTYPE html>"))
    check("no scripts in built markup", "<script" not in markup.lower())
    check("no remote font fetch", "fonts.googleapis" not in markup and "@import" not in markup)
    check("no em/en dashes in markup", "\u2013" not in markup and "\u2014" not in markup)
    check("width 1060", "width: 1060px" in markup)
    check("frame padding", "padding: 24px 26px 22px 26px" in markup)
    check("sheet fill", "background: #F4F3EF" in markup)
    check("sheet radius", "border-radius: 32px" in markup)
    check("sheet border", "border: 1px solid #E5E3DC" in markup)
    check("sheet shadow", "box-shadow: 0 2px 14px rgba(0, 0, 0, 0.035)" in markup)
    check("hero gradient", "radial-gradient(680px 270px at 36% 18%" in markup)
    check("title token", "font-size: 48px" in markup and "font-weight: 800" in markup)
    check("subtitle token", "font-size: 33px" in markup and "font-weight: 700" in markup)
    check("credit token", "font-size: 14.5px" in markup and "font-weight: 500" in markup)
    check("mono eyebrow token", "font-size: 11px" in markup and "#8E8B83" in markup)
    check("chip token", "font-size: 10px" in markup and "#E2DFD7" in markup)
    check("diagram svg", 'viewBox="0 0 920 176"' in markup and 'rx="22"' in markup)
    check("connector token", 'stroke="#D5D2CA" stroke-width="2"' in markup)
    check("anchor accent purple", "#8454F0" in markup)
    check("anchor dark", "background: #121212" in markup)
    check("mission text", "font-size: 15px" in markup)
    check("two-col token", "grid-template-columns: 1.18fr 0.82fr" in markup)
    check("three arms token", "grid-template-columns: repeat(3, 1fr)" in markup)
    check("dashed card token", "border: 1.5px dashed #CFCBC1" in markup)
    check("footer mono token", "font-size: 10px" in markup and "#939088" in markup)
    check("handle pill token", "font-size: 13.5px" in markup and "background: #111111" in markup)
    check("mascot eye pills slanted", "rotate(14" in markup)
    check("eyebrow uppercase", "PROMPT SHEET · WORKFLOW BLUEPRINT" in plain)
    check("chips uppercase", "BLIND ABLATION" in plain and "WORK ON COPIES" in plain)
    check("diagram labels", "Grok Bot" in plain and "saved skills" in plain and "Third Node" in plain)
    check("title emitted", "Audit Your Bot Rules" in plain)
    check("subtitle emitted", "4 steps · 3 blind arms · 1 scorecard" in plain)
    check("credit emitted", "adapted from Lauren Tan · @poteto" in plain)
    check("pills emitted", "Start Here" in plain and "Copy Prompt" in plain)
    check("anchor emitted", "CORE MISSION" in plain and "Copy this prompt and run the full audit." in plain and "Keep copies intact." in plain)
    check("generated step digits", "STEP 1 · PREPARE" in plain and "STEP 2 · GRADE" in plain)
    check("generated arm letters", "ARM A" in plain and "ARM B" in plain and "ARM C" in plain)
    check("checklist numbers", "1" in plain.split("\n") and "2" in plain.split("\n"))
    check("generated scorecard digits", "1 · SCORE" in plain and "3 · HARDEN" in plain)
    check("checklist items", "Open the log." in plain and "Delete dead prose." in plain)
    check("footer source normalized", "SOURCE: https://github.com/xai-org/x-algorithm/blob/main/Param.rs" in plain)
    check("footer preserves URL case", "Param.rs" in markup and "Param.rs" in plain)
    check("footer right", "GROK BOT PROMPT SHEET · @ALI_HOMSI" in plain)
    check("both handles", "@Ali_Homsi" in plain and "@ALI_HOMSI" in plain)
    check("plain text newline delimited", "\n" in plain and not plain.endswith("\n"))

    optional = _base_fixture()
    for key in ("credit", "diagram", "bot_subject", "alt"):
        optional.pop(key, None)
    optional["anchor_card"].pop("note", None)
    optional_norm = validate_spec(optional)
    optional_markup, optional_plain = build_html(optional)
    check("optional fields absent", "credit" not in optional_norm and "diagram" not in optional_norm)
    check("optional alt default", optional_norm["alt"] == f"{optional['title']}. {optional['subtitle']}")
    check("optional diagram absent", '<svg class="diagram-svg"' not in optional_markup)
    check("optional credit absent", "adapted from Lauren Tan" not in optional_plain)
    check("optional anchor note absent", "Keep copies intact." not in optional_plain)

    for count in (2, 3, 4):
        spec = _base_fixture()
        spec["diagram"] = [
            {"label": f"Node {i}", "sublabel": "label"} for i in range(count)
        ]
        spec.pop("bot_subject", None)
        try:
            validate_spec(spec)
            check(f"diagram nodes {count} accepted", True)
        except SpecError as exc:
            check(f"diagram nodes {count} accepted", False, str(exc))
    for bad_count in (1, 5):
        spec = _base_fixture()
        spec["diagram"] = [
            {"label": f"Node {i}", "sublabel": "label"} for i in range(bad_count)
        ]
        expect_spec_error(f"diagram nodes {bad_count} rejected", spec)

    for word_count, expected_ok in ((2, False), (3, True), (6, True), (7, False)):
        spec = _base_fixture()
        spec["title"] = " ".join(["Word"] * word_count)
        try:
            validate_spec(spec)
            ok = True
        except SpecError:
            ok = False
        check(f"title {word_count} words", ok == expected_ok)

    for subtitle, expected_ok in (
        ("one · two · three", True),
        ("one · two", False),
        ("one · two · three · four", False),
        ("one ·  · three", False),
    ):
        spec = _base_fixture()
        spec["subtitle"] = subtitle
        try:
            validate_spec(spec)
            ok = True
        except SpecError:
            ok = False
        check(f"subtitle {subtitle!r}", ok == expected_ok)

    esc_spec = _base_fixture()
    evil = '<script>alert("x") & \'y\'</script>'
    esc_spec["anchor_card"]["text"] = evil
    esc_spec["sections"][0]["checklist"][0] = evil
    esc_markup, esc_plain = build_html(esc_spec)
    check("script escaped", "<script>alert" not in esc_markup and "&lt;script&gt;alert" in esc_markup)
    check("quotes escaped", "&quot;x&quot;" in esc_markup and "&#x27;y&#x27;" in esc_markup)
    check("ampersand escaped", "&amp; &#x27;" in esc_markup)
    check("plain recorded before escaping", evil in esc_plain)

    def mutate(name, fn, cases):
        spec = _base_fixture()
        fn(spec)
        cases.append((name, spec))

    bad_cases = []
    mutate("unknown sheet key", lambda s: s.__setitem__("style", "body{}"), bad_cases)
    mutate("unknown anchor key", lambda s: s["anchor_card"].__setitem__("svg", "<svg/>"), bad_cases)
    mutate("empty string", lambda s: s["anchor_card"].__setitem__("text", "   "), bad_cases)
    mutate("control char", lambda s: s["anchor_card"].__setitem__("text", "line\nbreak"), bad_cases)
    mutate("em dash", lambda s: s["anchor_card"].__setitem__("text", "one \u2014 two"), bad_cases)
    mutate("en dash", lambda s: s["anchor_card"].__setitem__("text", "one \u2013 two"), bad_cases)
    mutate("double hyphen", lambda s: s["anchor_card"].__setitem__("text", "one -- two"), bad_cases)
    mutate("hashtag copy", lambda s: s["anchor_card"].__setitem__("text", "save this #AI workflow"), bad_cases)
    mutate("follower goal", lambda s: s["anchor_card"].__setitem__("text", "hit 1300 followers soon"), bad_cases)
    mutate("revenue target", lambda s: s["anchor_card"].__setitem__("text", "revenue target review"), bad_cases)
    mutate("mal prefix", lambda s: s["pills"].__setitem__("dark", "#Start"), bad_cases)
    mutate("malformed mascot color", lambda s: s["diagram"][0]["mascot"].__setitem__("color", "url(javascript:alert(1))"), bad_cases)
    mutate("unofficial mascot pair", lambda s: s["diagram"][0]["mascot"].update({"shape": "circle", "color": "#F87216"}), bad_cases)
    mutate("unofficial mascot shape", lambda s: s["diagram"][0]["mascot"].__setitem__("shape", "triangle"), bad_cases)
    mutate("mascot without bot_subject", lambda s: s.pop("bot_subject", None), bad_cases)
    mutate("mascot with bot_subject false", lambda s: s.__setitem__("bot_subject", False), bad_cases)
    mutate("nonbool bot_subject", lambda s: s.__setitem__("bot_subject", 1), bad_cases)
    mutate("empty footer", lambda s: s.__setitem__("source_footer", ""), bad_cases)
    mutate("footer without citation", lambda s: s.__setitem__("source_footer", "SOURCE: just a note"), bad_cases)
    mutate("footer repeated prefix", lambda s: s.__setitem__("source_footer", "SOURCE: SOURCE: https://example.com/x"), bad_cases)
    mutate("bad block type", lambda s: s["sections"][0].__setitem__("type", "grid"), bad_cases)
    mutate("dashed not last", lambda s: s["sections"].append(s["sections"].pop(0)), bad_cases)
    mutate("duplicate white layout", lambda s: s["sections"].__setitem__(1, dict(s["sections"][0])), bad_cases)
    mutate("scorecard earlier", lambda s: s["sections"].insert(0, s["sections"].pop()), bad_cases)
    mutate("one white layout only", lambda s: s.__setitem__("sections", [s["sections"][-1]]), bad_cases)
    mutate("empty chips", lambda s: s.__setitem__("chips", []), bad_cases)
    mutate("three chips", lambda s: s.__setitem__("chips", ["a", "b", "c"]), bad_cases)
    mutate("empty buckets", lambda s: s["sections"][0].__setitem__("buckets", []), bad_cases)
    mutate("empty checklist", lambda s: s["sections"][0].__setitem__("checklist", []), bad_cases)
    mutate("arms wrong count", lambda s: s["sections"][2].__setitem__("arms", s["sections"][2]["arms"][:2]), bad_cases)
    mutate("cells wrong count", lambda s: s["sections"][3].__setitem__("cells", s["sections"][3]["cells"][:2]), bad_cases)
    mutate("missing title", lambda s: s.pop("title", None), bad_cases)
    mutate("bool subtitle", lambda s: s.__setitem__("subtitle", True), bad_cases)
    for name, spec in bad_cases:
        expect_spec_error(name, spec)

    norm_spec = _base_fixture()
    norm_spec["source_footer"] = "SOURCE: https://github.com/xai-org/x-algorithm/blob/main/Param.rs"
    norm2 = validate_spec(norm_spec)
    check("single prefix normalized", norm2["source_footer"].startswith("SOURCE: https://github.com/"))
    check("no doubled prefix", norm2["source_footer"].count("SOURCE:") == 1)
    norm3_spec = _base_fixture()
    norm3_spec["source_footer"] = "commit abc1234 updated param.rs"
    norm3 = validate_spec(norm3_spec)
    check("prefix added", norm3["source_footer"] == "SOURCE: commit abc1234 updated param.rs")

    tmp_root = Path(tempfile.mkdtemp(prefix="sheet-renderer-selfcheck-"))
    try:
        spec_path = tmp_root / "spec.json"
        spec_path.write_text(json.dumps(base), encoding="utf-8")

        class _AlarmTimeout(Exception):
            pass

        def run_with_alarm(fn):
            if not hasattr(signal, "SIGALRM"):
                return fn()

            def on_alarm(signum, frame):
                raise _AlarmTimeout()

            previous = signal.signal(signal.SIGALRM, on_alarm)
            signal.alarm(2)
            try:
                return fn()
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, previous)

        fifo_path = tmp_root / "fifo_spec.json"
        os.mkfifo(fifo_path)
        try:
            run_with_alarm(lambda: _load_spec_with_fingerprint(fifo_path))
            check("fifo spec rejected immediately", False)
        except SpecError:
            check("fifo spec rejected immediately", True)
        except _AlarmTimeout:
            check("fifo spec rejected immediately", False, "timed out")
        try:
            run_with_alarm(lambda: _file_fingerprint(fifo_path))
            check("fifo fingerprint rejected immediately", False)
        except RenderError:
            check("fifo fingerprint rejected immediately", True)
        except _AlarmTimeout:
            check("fifo fingerprint rejected immediately", False, "timed out")
        bad_specs = (
            ("malformed UTF-8 spec", b'{"title": "\xff"}'),
            ("escaped lone surrogate spec", b'{"title": "\\ud800"}'),
            ("overflowing JSON float spec", b'{"n": 1e999}'),
        )
        for name, raw in bad_specs:
            bad_spec_path = tmp_root / (name.replace(" ", "_") + ".json")
            bad_spec_path.write_bytes(raw)
            try:
                _load_spec(bad_spec_path)
                check(f"{name} rejected", False)
            except SpecError:
                check(f"{name} rejected", True)
        collision_out = tmp_root / "out.png"
        try:
            _check_output_paths(collision_out, collision_out, None, allow_external=True)
            check("output collision rejected", False)
        except OutputError:
            check("output collision rejected", True)
        try:
            _check_output_paths(collision_out, None, collision_out, allow_external=True)
            check("meta/output collision rejected", False)
        except OutputError:
            check("meta/output collision rejected", True)
        try:
            _check_output_paths(collision_out, None, None, spec_path=collision_out, allow_external=True)
            check("output/spec collision rejected", False)
        except OutputError:
            check("output/spec collision rejected", True)
        try:
            _check_output_paths(spec_path, None, None, spec_path=spec_path, allow_external=True)
            check("spec as output rejected", False)
        except OutputError:
            check("spec as output rejected", True)
        check(
            "main rejects output alias spec",
            main(
                ["render", str(spec_path), "--out", str(spec_path)],
                allow_external=True,
            )
            == 2,
        )
        check(
            "main rejects meta alias spec",
            main(
                [
                    "render",
                    str(spec_path),
                    "--out",
                    str(collision_out),
                    "--meta-out",
                    str(spec_path),
                ],
                allow_external=True,
            )
            == 2,
        )
        check(
            "default sidecar alias fallback",
            _default_meta_path(spec_path.with_suffix(".png"), spec_path)
            == spec_path.with_suffix(".meta.json"),
        )

        hard_link_out = tmp_root / "hardlink.png"
        try:
            os.link(spec_path, hard_link_out)
        except OSError:
            check("hard link fixture available", False)
        else:
            try:
                _check_output_paths(
                    hard_link_out,
                    None,
                    None,
                    spec_path=spec_path,
                    allow_external=True,
                )
                check("hard link output/spec rejected", False)
            except OutputError:
                check("hard link output/spec rejected", True)
        link_a = tmp_root / "link_a.png"
        link_b = tmp_root / "link_b.html"
        link_a.write_bytes(b"x")
        try:
            os.link(link_a, link_b)
        except OSError:
            check("output hard link fixture available", False)
        else:
            try:
                _check_output_paths(
                    link_a, link_b, None, allow_external=True
                )
                check("hard link output/output rejected", False)
            except OutputError:
                check("hard link output/output rejected", True)
        lock_dest_a = tmp_root / "lock_dest_a.png"
        lock_dest_b = tmp_root / "lock_dest_b.png"

        def external_lock_path(dest):
            canon = _canon(dest)
            digest = hashlib.sha256(os.fsencode(str(canon))).hexdigest()[:24]
            return tmp_root / f".sheet_renderer.{digest}.lock"

        lock_a = external_lock_path(lock_dest_a)
        lock_b = external_lock_path(lock_dest_b)
        lock_a.write_bytes(b"")
        try:
            os.link(lock_a, lock_b)
        except OSError:
            check("hard-linked lock fixture available", False)
        else:
            try:
                lock_fds = _acquire_locks(
                    [_canon(lock_dest_a), _canon(lock_dest_b)], True
                )
                _release_locks(lock_fds)
                check("hard-linked overlapping destination lockfile rejected", False)
            except RenderError:
                check("hard-linked overlapping destination lockfile rejected", True)
        real_dir = tmp_root / "real"
        real_dir.mkdir()
        link_dir = tmp_root / "linkdir"
        try:
            link_dir.symlink_to(real_dir, target_is_directory=True)
        except OSError:
            check("symlink ancestor fixture available", False)
        else:
            try:
                _check_output_paths(
                    link_dir / "sheet.png", None, None, allow_external=True
                )
                check("symlink ancestor output rejected", False)
            except OutputError:
                check("symlink ancestor output rejected", True)
            try:
                leaked = _open_parent(link_dir / "sheet.png")
                os.close(leaked[0])
                check("pinned dir rejects symlink ancestor", False)
            except OutputError:
                check("pinned dir rejects symlink ancestor", True)

        fake = FakeRunner(height=900)
        out_png = tmp_root / "sheet.png"
        html_out = tmp_root / "sheet.html"
        meta_out = tmp_root / "sheet.meta.json"
        meta = render(base, out_png, html_out=html_out, meta_out=meta_out, runner=fake, allow_external=True)
        check("meta keys", set(meta) == {"image_path", "image_text", "alt", "source_line", "width", "height"})
        check("meta absolute path", os.path.isabs(meta["image_path"]) and Path(meta["image_path"]) == out_png.resolve())
        check("meta dims", meta["width"] == 2120 and meta["height"] == 1800)
        check("meta image_text matches", meta["image_text"] == build_html(base)[1])
        check("meta alt", meta["alt"] == normalized["alt"])
        check("meta source_line", meta["source_line"] == normalized["source_footer"])
        check("PNG created", out_png.is_file() and _png_dims(out_png.read_bytes()) == (2120, 1800))
        check("HTML created", html_out.is_file() and html_out.read_text(encoding="utf-8") == markup)
        check("meta file created", meta_out.is_file() and json.loads(meta_out.read_text(encoding="utf-8")) == meta)
        check("spec unchanged", json.loads(spec_path.read_text(encoding="utf-8")) == base)
        check("two chrome calls", len(fake.calls) == 2)
        check("dump-dom then screenshot", "--dump-dom" in fake.calls[0] and any(a.startswith("--screenshot=") for a in fake.calls[1]))
        check("no no-sandbox", all("--no-sandbox" not in a for c in fake.calls for a in c))
        check("local file uri", all(any(arg.startswith("file://") for arg in c) for c in fake.calls))
        check("virtual time budget", all("--virtual-time-budget=5000" in c for c in fake.calls))
        check("scale factor 2", all("--force-device-scale-factor=2" in c for c in fake.calls))
        check("temp profile", all(any(a.startswith("--user-data-dir=") for a in c) for c in fake.calls))

        alias_spec = tmp_root / "alias.json"
        alias_spec.write_text(json.dumps(base), encoding="utf-8")
        alias_out = alias_spec.with_suffix(".png")
        rc = main(["render", str(alias_spec), "--out", str(alias_out)], runner=FakeRunner(height=900), allow_external=True)
        expected_meta = alias_spec.with_suffix(".meta.json")
        check("main mock exit 0", rc == 0)
        check("main fallback sidecar exists", expected_meta.is_file())
        check("main spec unchanged", json.loads(alias_spec.read_text(encoding="utf-8")) == base)

        original_design_spec_path = globals()["DESIGN_SPEC_PATH"]
        missing_design_out = tmp_root / "missing_design.png"
        try:
            globals()["DESIGN_SPEC_PATH"] = tmp_root / "missing-design-spec.md"
            try:
                render(
                    base,
                    missing_design_out,
                    runner=FakeRunner(height=900),
                    allow_external=True,
                )
            except RenderError as exc:
                check(
                    "missing design spec rejected",
                    "design spec missing" in str(exc),
                    str(exc),
                )
            else:
                check("missing design spec rejected", False)
        finally:
            globals()["DESIGN_SPEC_PATH"] = original_design_spec_path
        check("missing design spec published no output", not missing_design_out.exists())

        mutated_spec_path = tmp_root / "mutated_spec.json"
        mutated_spec_path.write_text(json.dumps(base), encoding="utf-8")
        mutated_out = tmp_root / "mutated_spec.png"
        mutated_meta = tmp_root / "mutated_spec.meta.json"
        original_spec_stat = mutated_spec_path.stat()

        class SpecMutatingRunner(FakeRunner):
            def __call__(self, argv, timeout=None):
                result = super().__call__(argv, timeout=timeout)
                with open(mutated_spec_path, "r+b") as handle:
                    handle.seek(0)
                    handle.truncate(0)
                    mutated = dict(base)
                    mutated["title"] = "Audit Your Bot Rulez"
                    handle.write(json.dumps(mutated).encode("utf-8"))
                    handle.flush()
                    os.fsync(handle.fileno())
                return result

        try:
            render(
                base,
                mutated_out,
                meta_out=mutated_meta,
                spec_path=mutated_spec_path,
                runner=SpecMutatingRunner(height=900),
                allow_external=True,
            )
            check("in-place spec edit rejected", False)
        except RenderError as exc:
            check(
                "in-place spec edit rejected",
                "input spec changed during render" in str(exc),
                str(exc),
            )
        changed_spec_stat = mutated_spec_path.stat()
        check(
            "in-place spec edit kept inode",
            (changed_spec_stat.st_dev, changed_spec_stat.st_ino)
            == (original_spec_stat.st_dev, original_spec_stat.st_ino),
        )
        check(
            "in-place spec edit published no output",
            not mutated_out.exists() and not mutated_meta.exists(),
        )

        stage_spec_path = tmp_root / "stage_spec.json"
        stage_spec_path.write_text(json.dumps(base), encoding="utf-8")
        stage_out = tmp_root / "stage_out.png"
        stage_meta = tmp_root / "stage_out.meta.json"
        original_stage_write_dir = _stage_write_dir
        stage_mutation = {"done": False}

        def mutating_stage_write_dir(dfd, name, data, mode):
            result = original_stage_write_dir(dfd, name, data, mode)
            if not stage_mutation["done"] and name == stage_out.name:
                stage_mutation["done"] = True
                with open(stage_spec_path, "r+b") as handle:
                    handle.seek(0)
                    handle.truncate(0)
                    mutated = dict(base)
                    mutated["title"] = "Staged Edit Rulez"
                    handle.write(json.dumps(mutated).encode("utf-8"))
                    handle.flush()
                    os.fsync(handle.fileno())
            return result

        stage_blocked = False
        try:
            globals()["_stage_write_dir"] = mutating_stage_write_dir
            try:
                render(
                    base,
                    stage_out,
                    meta_out=stage_meta,
                    spec_path=stage_spec_path,
                    runner=FakeRunner(height=900),
                    allow_external=True,
                )
            except RenderError as exc:
                stage_blocked = "input spec changed during render" in str(exc)
        finally:
            globals()["_stage_write_dir"] = original_stage_write_dir
        check("spec edit during staging rejects before publish", stage_blocked)
        check(
            "spec edit during staging published no output",
            stage_mutation["done"]
            and not stage_out.exists()
            and not stage_meta.exists(),
        )

        def png_chunk(tag, body):
            return (
                struct.pack(">I", len(body))
                + tag
                + body
                + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)
            )

        def png_image(ihdr, *idat_parts, palette=None):
            header = PNG_SIGNATURE + png_chunk(b"IHDR", ihdr)
            if palette is not None:
                header += png_chunk(b"PLTE", palette)
            return (
                header
                + b"".join(png_chunk(b"IDAT", part) for part in idat_parts)
                + png_chunk(b"IEND", b"")
            )

        ihdr_rgb = struct.pack(">IIBBBBB", 4, 2, 8, 2, 0, 0, 0)
        good_raw = b"\x00" * 26
        good_idat = zlib.compress(good_raw, 6)
        good_png = png_image(ihdr_rgb, good_idat)
        check("valid small PNG accepted", _parse_png(good_png) == (4, 2))
        split_png = png_image(
            ihdr_rgb, good_idat[:1], good_idat[1:-3], good_idat[-3:-1], good_idat[-1:]
        )
        check(
            "split PNG zlib header and trailer accepted", _parse_png(split_png) == (4, 2)
        )

        wide_width = PNG_INFLATE_SLICE // 8
        ihdr_wide = struct.pack(">IIBBBBB", wide_width, 2, 16, 6, 0, 0, 0)
        wide_row = b"\x00" * (1 + wide_width * 8)
        for compression in (0, 6):
            wide_png = png_image(ihdr_wide, zlib.compress(wide_row * 2, compression))
            check(
                f"wide PNG rows accepted at level {compression}",
                _parse_png(wide_png) == (wide_width, 2),
            )

        ihdr_adam7 = struct.pack(">IIBBBBB", 3, 3, 8, 2, 0, 0, 1)
        adam7_raw = b"".join(
            bytes([index % 5]) + b"\x00" * (3 * pass_width)
            for index, pass_width in enumerate((1, 1, 2, 1, 1, 3))
        )
        adam7_png = png_image(ihdr_adam7, zlib.compress(adam7_raw))
        check("tiny Adam7 passes accepted", _parse_png(adam7_png) == (3, 3))

        ihdr_packed = struct.pack(">IIBBBBB", 9, 1, 1, 3, 0, 0, 0)
        packed_png = png_image(
            ihdr_packed,
            zlib.compress(b"\x00\x55\x80"),
            palette=b"\x00\x00\x00\xff\xff\xff",
        )
        check("packed PNG palette accepted", _parse_png(packed_png) == (9, 1))

        bad_crc = bytearray(good_png)
        bad_crc[-1] ^= 0xFF
        bad_color_ihdr = struct.pack(">IIBBBBB", 4, 2, 4, 2, 0, 0, 0)
        palette_ihdr = struct.pack(">IIBBBBB", 4, 2, 8, 3, 0, 0, 0)
        malformed_pngs = (
            ("bad PNG CRC", bytes(bad_crc)),
            ("malformed PNG truncated chunk", good_png[:-5]),
            (
                "empty PNG IDAT chunk",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", ihdr_rgb)
                + png_chunk(b"IDAT", b"")
                + png_chunk(b"IEND", b""),
            ),
            (
                "nonconsecutive PNG IDAT chunks",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", ihdr_rgb)
                + png_chunk(b"IDAT", good_idat[:4])
                + png_chunk(b"tEXt", b"k\x00v")
                + png_chunk(b"IDAT", good_idat[4:])
                + png_chunk(b"IEND", b""),
            ),
            (
                "unknown critical PNG chunk",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", ihdr_rgb)
                + png_chunk(b"ABCD", b"x")
                + png_chunk(b"IDAT", good_idat)
                + png_chunk(b"IEND", b""),
            ),
            (
                "bad PNG color-depth pair",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", bad_color_ihdr)
                + png_chunk(b"IDAT", good_idat)
                + png_chunk(b"IEND", b""),
            ),
            (
                "PNG palette missing PLTE",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", palette_ihdr)
                + png_chunk(b"IDAT", good_idat)
                + png_chunk(b"IEND", b""),
            ),
            (
                "truncated PNG zlib stream",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", ihdr_rgb)
                + png_chunk(b"IDAT", good_idat[:-2])
                + png_chunk(b"IEND", b""),
            ),
            (
                "bad PNG filter byte 5",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", ihdr_rgb)
                + png_chunk(
                    b"IDAT",
                    zlib.compress((b"\x05" + b"\x00" * 12) * 2, 6),
                )
                + png_chunk(b"IEND", b""),
            ),
            (
                "interlaced PNG bad filter byte 5",
                PNG_SIGNATURE
                + png_chunk(
                    b"IHDR", struct.pack(">IIBBBBB", 4, 2, 8, 2, 0, 0, 1)
                )
                + png_chunk(
                    b"IDAT",
                    zlib.compress(b"\x00" * 15 + b"\x05" + b"\x00" * 12, 6),
                )
                + png_chunk(b"IEND", b""),
            ),
            (
                "PNG palette exceeds bit depth",
                PNG_SIGNATURE
                + png_chunk(
                    b"IHDR", struct.pack(">IIBBBBB", 4, 2, 1, 3, 0, 0, 0)
                )
                + png_chunk(b"PLTE", b"\x00" * 9)
                + png_chunk(b"IDAT", zlib.compress(b"\x00" * 4, 6))
                + png_chunk(b"IEND", b""),
            ),
            (
                "trailing data after PNG zlib stream",
                PNG_SIGNATURE
                + png_chunk(b"IHDR", ihdr_rgb)
                + png_chunk(b"IDAT", good_idat + b"\xde\xad\xbe\xef")
                + png_chunk(b"IEND", b""),
            ),
            (
                "bad PNG filter across output slices",
                png_image(ihdr_wide, zlib.compress(wide_row + b"\x05" + wide_row[1:])),
            ),
            (
                "PNG zlib EOF before the last byte",
                png_image(ihdr_rgb, zlib.compress(good_raw[:-1])),
            ),
            (
                "one surplus PNG image byte",
                png_image(ihdr_rgb, zlib.compress(good_raw + b"\x00")),
            ),
            ("concatenated PNG zlib streams", png_image(ihdr_rgb, good_idat * 2)),
            ("extra IDAT after PNG zlib EOF", png_image(ihdr_rgb, good_idat, good_idat)),
            (
                "over-expanding PNG image data",
                png_image(ihdr_rgb, zlib.compress(good_raw + wide_row * 4)),
            ),
        )
        for name, blob in malformed_pngs:
            try:
                _parse_png(blob)
                check(f"{name} rejected", False)
            except RenderError:
                check(f"{name} rejected", True)

        over_cap_ihdr = struct.pack(">IIBBBBB", 8192, 1536, 16, 6, 0, 0, 0)
        try:
            _parse_png(png_image(over_cap_ihdr, good_idat))
            check("PNG raw cap enforced", False)
        except RenderError as exc:
            check("PNG raw cap enforced", str(exc) == "PNG image data is too large")

        fail_png = tmp_root / "pubfail.png"
        fail_html = tmp_root / "pubfail.html"
        fail_meta = tmp_root / "pubfail.meta.json"
        fail_meta.write_text(json.dumps({"stale": True}), encoding="utf-8")
        original_replace = os.replace

        def failing_replace(src, dst, *, src_dir_fd=None, dst_dir_fd=None):
            if str(dst) == fail_meta.name:
                raise OSError("simulated metadata publication failure")
            return original_replace(
                src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd
            )

        try:
            os.replace = failing_replace
            try:
                render(
                    base,
                    fail_png,
                    html_out=fail_html,
                    meta_out=fail_meta,
                    runner=FakeRunner(height=900),
                    allow_external=True,
                )
                check("publish failure rejected", False)
            except RenderError:
                check("publish failure rejected", True)
        finally:
            os.replace = original_replace
        check(
            "publish failure after PNG replaced",
            fail_png.is_file()
            and _png_dims(fail_png.read_bytes()) == (2120, 1800),
        )
        check("publish failure html replaced", fail_html.is_file())
        check("publish failure invalidated metadata", not fail_meta.exists())

        html_file = tmp_root / "measure.html"
        html_file.write_text(markup, encoding="utf-8")
        event_file = tmp_root / "measure_event.html"
        event_file.write_text(
            "<!DOCTYPE html><html><head></head><body>"
            '<div onclick="alert(1)">x</div></body></html>',
            encoding="utf-8",
        )
        try:
            measure_height(event_file, runner=FakeRunner(height=900))
            check("active event-handler markup rejected", False)
        except RenderError:
            check("active event-handler markup rejected", True)
        for name, kwargs in (
            ("missing height", {"height": None}),
            ("nonnumeric height", {"height": "abc"}),
            ("missing overflow", {"overflow": None}),
            ("overflow flag", {"overflow": "1"}),
            ("too small height", {"height": 100}),
            ("too large height", {"height": 9000}),
        ):
            try:
                measure_height(html_file, runner=FakeRunner(**kwargs))
                check(f"invalid height {name}", False)
            except RenderError:
                check(f"invalid height {name}", True)

        class ShotErrorRunner(FakeRunner):
            def __init__(self, mode):
                super().__init__(height=900)
                self.mode = mode

            def __call__(self, argv, timeout=None):
                if "--dump-dom" in argv:
                    return super().__call__(argv, timeout=timeout)
                self.calls.append(list(argv))
                if self.mode == "exit":
                    return argparse.Namespace(returncode=1, stdout="", stderr="")
                raise subprocess.TimeoutExpired(argv, timeout)

        for name, runner in (
            ("nonzero screenshot exit", ShotErrorRunner("exit")),
            ("screenshot timeout", ShotErrorRunner("timeout")),
        ):
            out_bad = tmp_root / (name.replace(" ", "_") + ".png")
            meta_bad = out_bad.with_suffix(".json")
            try:
                render(base, out_bad, meta_out=meta_bad, runner=runner, allow_external=True)
                check(f"render {name} rejected", False)
            except RenderError:
                check(
                    f"render {name} rejected no outputs",
                    not out_bad.exists() and not meta_bad.exists(),
                )

        for name, runner in (
            ("absent png", FakeRunner(height=900, write_png=False)),
            ("invalid PNG signature", FakeRunner(height=900, png_dims=None)),
            ("wrong PNG dims", FakeRunner(height=900, png_dims=(2120, 1000))),
            ("wrong PNG width", FakeRunner(height=900, png_dims=(2000, 1800))),
        ):
            out_bad = tmp_root / (name.replace(" ", "_") + ".png")
            meta_bad = out_bad.with_suffix(".json")
            try:
                render(base, out_bad, meta_out=meta_bad, runner=runner, allow_external=True)
                check(f"render {name} rejected", False)
            except RenderError:
                check(
                    f"render {name} rejected no outputs",
                    not out_bad.exists() and not meta_bad.exists(),
                )

        check("image_text nonblank", bool(meta["image_text"].strip()))
        check("alt nonblank", bool(meta["alt"].strip()))
        check(
            "source_line matches lint-images SOURCE",
            bool(SOURCE_LINT_RE.search(meta["image_text"] + "\n" + meta["source_line"])),
        )
        check("dims ints", isinstance(meta["width"], int) and isinstance(meta["height"], int))

        compact_samples = [
            {
                "format": "prompt_split",
                "eyebrow": "Prompt Card · Coding Agents",
                "chips": ["GPT-6.3", "Read Only"],
                "title": "Clean Your AGENTS.md",
                "subtitle": "1 paste · cut bloat · measurable done",
                "action_pill": "Copy Prompt",
                "prompt": {
                    "pill": "Copy Prompt",
                    "label": "Paste Into Agent",
                    "tag": "Safe Diff",
                    "lead": "Audit AGENTS.md without editing live files.",
                    "steps": ["Flag stale rules.", "Add pass/fail checks."],
                    "note": "Keep original untouched until tested.",
                },
                "left_col": {
                    "pill": "Cut",
                    "label": "Trim Out",
                    "tag": "Noise",
                    "tone": "rose",
                    "mark": "×",
                    "items": [
                        {"title": "Babysitting", "text": "Old step-by-step reminders."},
                        {"title": "Slogans", "text": "Vague quality advice."},
                    ],
                },
                "right_col": {
                    "pill": "Keep",
                    "label": "High Signal",
                    "tag": "Checks",
                    "tone": "green",
                    "mark": "✓",
                    "items": [
                        {"title": "Commands", "text": "Exact build and test runs."},
                        {"title": "Done Gate", "text": "Pass/fail completion check."},
                    ],
                },
                "sheet_type": "Prompt Split Card",
            },
            {
                "format": "prompt_window",
                "eyebrow": "Prompt Window · Workflow",
                "chips": ["1 Paste"],
                "title": "Daily Swipe Miner",
                "subtitle": "Extract recurring questions from replies",
                "prompt": {
                    "pill": "Copy Prompt",
                    "label": "Run On Replies",
                    "tag": "General",
                    "text": "Group all reply questions by topic and frequency.",
                },
                "steps": [
                    {"title": "Export Replies", "text": "Grab 20 recent threads."},
                    {"title": "Rank Themes", "text": "Sort by repeat count."},
                    {"title": "Draft 1 Post", "text": "Answer the top question."},
                ],
                "sheet_type": "Prompt Window",
            },
            {
                "format": "concept_hero",
                "eyebrow": "Concept Card · X Growth",
                "chips": ["Zero Fluff"],
                "title": "Mine Replies For Ideas",
                "subtitle": "Group repeated niche questions into posts that people already asked for",
                "pills": ["Step-by-step in post", "No guesswork"],
                "callout": {"pill": "Rule", "text": "If 3 people ask it in replies, turn it into a post."},
                "sheet_type": "Concept Card",
            },
            {
                "format": "checklist_table",
                "eyebrow": "Checklist · Copy Editing",
                "chips": ["Quick Gate"],
                "title": "CTA Trigger Table",
                "subtitle": "Tell readers the exact action you want",
                "rows": [
                    {"left": "Want replies", "right": "Ask a concrete question at the end."},
                    {"left": "Want bookmarks", "right": "Ship a copyable prompt or table."},
                    {"left": "Want profile clicks", "right": "Point to one clear pinned resource."},
                ],
                "sheet_type": "Checklist Table",
            },
            {
                "format": "schedule_grid",
                "eyebrow": "Schedule · Weekly Loop",
                "chips": ["5 Days"],
                "title": "Weekly Post Rhythm",
                "subtitle": "Plan once, ship cleanly all week",
                "columns": [
                    {"day": "Mon", "items": ["Research niche waves", "Draft 2 ideas"]},
                    {"day": "Wed", "items": ["Ship 1 prompt card", "Audit replies"]},
                    {"day": "Fri", "items": ["Review top bookmarks", "Prune weak hooks"]},
                ],
                "summary": "TOTAL: 3 FOCUSED SESSIONS · ZERO DAILY SCRAMBLE",
                "sheet_type": "Schedule Grid",
            },
            {
                "format": "reference_index",
                "eyebrow": "Reference Index · Commands",
                "chips": ["2 Columns"],
                "title": "Agent Command Map",
                "subtitle": "Core commands grouped by task",
                "anchor": {
                    "pill": "Index",
                    "title": "Quick Map",
                    "text": "Keep the commands you run every day in one view.",
                },
                "columns": [
                    [{"title": "Inspect", "entries": [{"cmd": "/status", "desc": "Check active session"}]}],
                    [{"title": "Verify", "entries": [{"cmd": "/diff", "desc": "Review file changes"}]}],
                ],
                "sheet_type": "Reference Index",
            },
            {
                "format": "cover_slide",
                "eyebrow": "Field Notes · Multi-Slide Pack",
                "chips": ["5 Slides"],
                "title": "Prompt Pack Vol 1",
                "subtitle": "Tested coding-agent prompts for daily repo work",
                "pills": ["Swipe to copy", "General templates"],
                "index_items": ["01 · AGENTS.md audit", "02 · Safe diff checklist"],
                "sheet_type": "Cover Slide",
            },
        ]
        for sample in compact_samples:
            html_s, text_s = build_html(sample)
            _validate_clean_markup(html_s)
            check(f"format {sample['format']} builds cleanly", bool(text_s.strip()))
        try:
            validate_spec({"format": "unknown_format_xyz"})
            check("unknown format rejected", False)
        except SpecError:
            check("unknown format rejected", True)
    finally:
        import shutil

        shutil.rmtree(tmp_root, ignore_errors=True)

    if failures:
        print("sheet_renderer selfcheck FAIL:")
        for failure in failures:
            print(f"  {failure}")
        return 1
    print("sheet_renderer selfcheck ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

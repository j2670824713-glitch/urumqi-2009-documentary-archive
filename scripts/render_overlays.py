#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Renders all 22+ documentary visual overlays (Layers 1, 2, 3 on transparent 1920x1080 PNG)
and both minimalist YouTube cover thumbnails using Playwright + Chromium.
"""

import json
from pathlib import Path
from playwright.sync_api import sync_playwright

from script_data import BEATS, CHAPTERS

ROOT = Path("/home/antigravity/urumqi-2009-documentary")
OVERLAYS_DIR = ROOT / "build" / "overlays"
COVERS_DIR = ROOT / "covers"
BG_DIR = ROOT / "assets" / "backgrounds"

CH_MAP = {c["num"]: c for c in CHAPTERS}

COMMON_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px; height: 1080px;
  overflow: hidden;
  background: transparent;
  color: #EFECE6;
  font-family: "Noto Sans CJK SC", "WenQuanYi Zen Hei", sans-serif;
  -webkit-font-smoothing: antialiased;
}
.serif { font-family: "Noto Serif CJK SC", serif; }
.mono  { font-family: "Noto Sans Mono CJK SC", monospace; }

/* Frame Layout */
.canvas {
  position: relative;
  width: 1920px; height: 1080px;
}

/* Subtle documentary vignette & architectural border guides */
.frame-guide {
  position: absolute;
  inset: 28px 40px 28px 40px;
  border: 1px solid rgba(239, 236, 230, 0.08);
  pointer-events: none;
}

/* Layer 1: Fixed Top-Left Timeline Ruler */
.timeline-bar {
  position: absolute;
  top: 46px; left: 68px;
  width: 680px;
  z-index: 20;
}
.tl-head {
  display: flex; align-items: baseline; gap: 16px;
  margin-bottom: 10px;
}
.tl-date {
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 26px; font-weight: 700;
  color: #EFECE6; letter-spacing: 1.5px;
}
.tl-sub {
  font-size: 16px; color: #C88A4B; letter-spacing: 1px;
  font-weight: 500;
}
.tl-track-wrap {
  position: relative;
  height: 28px;
}
.tl-line {
  position: absolute; top: 8px; left: 0; right: 0;
  height: 1px; background: rgba(239, 236, 230, 0.24);
}
.tl-fill {
  position: absolute; top: 8px; left: 0;
  height: 2px; background: #C88A4B;
}
.tl-dot {
  position: absolute; top: 3px;
  width: 11px; height: 11px; border-radius: 50%;
  background: #C88A4B;
  box-shadow: 0 0 0 4px rgba(200, 138, 75, 0.25);
  transform: translateX(-50%);
}
.tl-ticks {
  position: absolute; top: 15px; left: 0; right: 0;
  display: flex; justify-content: space-between;
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 11px; color: rgba(239, 236, 230, 0.45);
  letter-spacing: 0.5px;
}

/* Top-Right Chapter Indicator */
.chapter-tag {
  position: absolute;
  top: 48px; right: 68px;
  text-align: right;
  z-index: 20;
}
.chapter-code {
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 13px; letter-spacing: 2.5px;
  color: #C88A4B; margin-bottom: 4px;
}
.chapter-name {
  font-size: 20px; font-weight: 500;
  color: rgba(239, 236, 230, 0.85);
  letter-spacing: 1.5px;
}

/* Safe Content Container (leaves top 138px for timeline, bottom 145px for subtitles) */
.stage {
  position: absolute;
  top: 138px; left: 68px; right: 68px; bottom: 145px;
  display: flex; flex-direction: column; justify-content: center;
}

/* Archival Card Components */
.card {
  background: rgba(20, 23, 27, 0.78);
  border: 1px solid rgba(239, 236, 230, 0.14);
  border-top: 2px solid rgba(200, 138, 75, 0.72);
  padding: 26px 30px;
  backdrop-filter: blur(8px);
}
.card-slate {
  background: rgba(20, 23, 27, 0.78);
  border: 1px solid rgba(239, 236, 230, 0.14);
  border-top: 2px solid rgba(122, 148, 168, 0.78);
  padding: 26px 30px;
  backdrop-filter: blur(8px);
}
.card-muted {
  background: rgba(20, 23, 27, 0.76);
  border: 1px solid rgba(239, 236, 230, 0.13);
  border-top: 2px solid rgba(239, 236, 230, 0.35);
  padding: 26px 30px;
  backdrop-filter: blur(8px);
}
.kicker {
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 13px; letter-spacing: 2px;
  color: #C88A4B; text-transform: uppercase;
  margin-bottom: 10px;
}
.kicker-blue {
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 13px; letter-spacing: 2px;
  color: #8CA8BE; text-transform: uppercase;
  margin-bottom: 10px;
}
.h2 {
  font-family: "Noto Serif CJK SC", serif;
  font-size: 34px; font-weight: 700;
  color: #EFECE6; line-height: 1.35;
  margin-bottom: 16px;
}
.h3 {
  font-family: "Noto Serif CJK SC", serif;
  font-size: 24px; font-weight: 700;
  color: #EFECE6; line-height: 1.4;
  margin-bottom: 12px;
}
.body-txt {
  font-size: 20px; line-height: 1.72;
  color: rgba(239, 236, 230, 0.86);
}
.small-txt {
  font-size: 16px; line-height: 1.65;
  color: rgba(239, 236, 230, 0.72);
}
.source-foot {
  margin-top: 16px; padding-top: 12px;
  border-top: 1px solid rgba(239, 236, 230, 0.10);
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 13px; color: rgba(239, 236, 230, 0.52);
  letter-spacing: 0.6px;
}
.badge {
  display: inline-block;
  padding: 4px 12px;
  font-size: 13px; letter-spacing: 1px;
  border: 1px solid rgba(200, 138, 75, 0.55);
  color: #E2B07A;
  background: rgba(200, 138, 75, 0.10);
  margin-bottom: 12px;
}
.badge-blue {
  display: inline-block;
  padding: 4px 12px;
  font-size: 13px; letter-spacing: 1px;
  border: 1px solid rgba(122, 148, 168, 0.55);
  color: #A4C0D6;
  background: rgba(122, 148, 168, 0.12);
  margin-bottom: 12px;
}
.badge-gray {
  display: inline-block;
  padding: 4px 12px;
  font-size: 13px; letter-spacing: 1px;
  border: 1px solid rgba(239, 236, 230, 0.28);
  color: rgba(239, 236, 230, 0.78);
  background: rgba(239, 236, 230, 0.06);
  margin-bottom: 12px;
}
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; }
.grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 24px; }
.split-map { display: grid; grid-template-columns: 1.28fr 0.92fr; gap: 30px; align-items: stretch; height: 100%; }
.big-num {
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 54px; font-weight: 700;
  color: #EFECE6; line-height: 1.1;
}
.big-num-amber {
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 54px; font-weight: 700;
  color: #D99B58; line-height: 1.1;
}
.map-panel {
  background: rgba(17, 20, 24, 0.80);
  border: 1px solid rgba(239, 236, 230, 0.14);
  position: relative;
  overflow: hidden;
  display: flex; flex-direction: column;
}
.map-header {
  padding: 14px 22px;
  border-bottom: 1px solid rgba(239, 236, 230, 0.10);
  display: flex; justify-content: space-between; align-items: center;
  font-family: "Noto Sans Mono CJK SC", monospace;
  font-size: 13px; color: rgba(239, 236, 230, 0.65);
  letter-spacing: 1.2px;
}
"""


def urumqi_svg_map(mode: str) -> str:
    """
    Accurate schematic 2D vector map of central Urumqi (Tianshan / Saybagh districts)
    showing relative positions of publicly reported landmarks:
    - 人民广场 (North-Center)
    - 人民路 & 南门 (South of People's Square)
    - 解放南路 (Main N-S artery running South)
    - 新华南路 (Parallel West artery)
    - 山西巷 (East side off Jiefang South Rd)
    - 二道桥 / 国际大巴扎 (South section of Jiefang South Rd)
    - 外环路 (Outer ring road encircling center)
    """
    show_south = mode in ("south_move", "2018", "july7")
    show_2018 = mode == "2018"
    show_july7 = mode == "july7"

    extra_layers = ""
    if show_south:
        extra_layers += """
        <!-- Movement route south -->
        <path d="M 465 185 L 465 290 L 478 445 L 478 525" fill="none" stroke="#C88A4B" stroke-width="3.5" stroke-dasharray="10 7" opacity="0.9"/>
        <path d="M 478 445 L 548 445" fill="none" stroke="#C88A4B" stroke-width="3" stroke-dasharray="8 6" opacity="0.85"/>
        <polygon points="478,538 470,520 486,520" fill="#C88A4B"/>
        """

    if show_2018:
        extra_layers += """
        <!-- Muted amber geometric diffusion rings (non-graphic spatial spread) -->
        <circle cx="555" cy="445" r="56" fill="rgba(181,94,84,0.16)" stroke="#B55E54" stroke-width="1.5" stroke-dasharray="5 5"/>
        <circle cx="465" cy="295" r="46" fill="rgba(181,94,84,0.15)" stroke="#B55E54" stroke-width="1.5" stroke-dasharray="5 5"/>
        <circle cx="478" cy="545" r="72" fill="rgba(181,94,84,0.18)" stroke="#B55E54" stroke-width="1.8"/>
        <circle cx="332" cy="465" r="50" fill="rgba(181,94,84,0.14)" stroke="#B55E54" stroke-width="1.4" stroke-dasharray="5 5"/>
        <ellipse cx="470" cy="420" rx="265" ry="230" fill="none" stroke="rgba(181,94,84,0.45)" stroke-width="2" stroke-dasharray="12 8"/>
        """

    if show_july7:
        extra_layers += """
        <!-- Police separation lines between commercial/residential zones on July 7 -->
        <line x1="250" y1="345" x2="680" y2="345" stroke="#7A94A8" stroke-width="4" stroke-dasharray="14 6"/>
        <rect x="338" y="328" width="256" height="32" rx="2" fill="#18222C" stroke="#7A94A8" stroke-width="1.2"/>
        <text x="466" y="349" text-anchor="middle" fill="#B5D0E6" font-size="14" font-family="Noto Sans CJK SC">警方路障隔离与防暴疏导防线</text>
        <circle cx="465" cy="220" r="34" fill="rgba(200,138,75,0.16)" stroke="#C88A4B" stroke-width="1.5"/>
        <circle cx="478" cy="535" r="46" fill="rgba(122,148,168,0.15)" stroke="#7A94A8" stroke-width="1.5"/>
        """

    return f"""
    <svg viewBox="0 0 940 680" width="100%" height="100%" style="flex:1;">
      <defs>
        <pattern id="grid40" width="40" height="40" patternUnits="userSpaceOnUse">
          <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(239,236,230,0.045)" stroke-width="1"/>
        </pattern>
      </defs>
      <rect width="940" height="680" fill="url(#grid40)"/>

      <!-- District water/river hint (River Beach / 河滩快速路 corridor on West) -->
      <path d="M 190 20 C 195 210, 175 420, 185 660" fill="none" stroke="rgba(122,148,168,0.22)" stroke-width="16"/>
      <text x="150" y="340" fill="rgba(122,148,168,0.52)" font-size="13" writing-mode="tb" font-family="Noto Sans CJK SC">河滩快速路轴线</text>

      <!-- Outer Ring Road (外环路) -->
      <path d="M 225 90 Q 470 42 735 110 Q 825 340 735 585 Q 470 645 235 570 Q 175 340 225 90 Z"
            fill="none" stroke="rgba(239,236,230,0.26)" stroke-width="3.5"/>
      <text x="752" y="215" fill="rgba(239,236,230,0.55)" font-size="15" font-family="Noto Sans CJK SC">外环路</text>

      <!-- Major Street Network -->
      <!-- Zhongshan Rd / Guangming Rd -->
      <line x1="215" y1="185" x2="735" y2="185" stroke="rgba(239,236,230,0.24)" stroke-width="3"/>
      <!-- Renmin Road (人民路) -->
      <line x1="215" y1="292" x2="740" y2="292" stroke="rgba(239,236,230,0.34)" stroke-width="4"/>
      <!-- Tuanjie Road / Shengli Road area -->
      <line x1="220" y1="445" x2="725" y2="445" stroke="rgba(239,236,230,0.24)" stroke-width="2.5"/>
      <line x1="225" y1="538" x2="710" y2="538" stroke="rgba(239,236,230,0.26)" stroke-width="3"/>

      <!-- Xinhua South Road (新华南路) -->
      <line x1="332" y1="95" x2="332" y2="615" stroke="rgba(239,236,230,0.32)" stroke-width="3.5"/>
      <!-- Jiefang North/South Road (解放北路/解放南路) -->
      <line x1="465" y1="85" x2="465" y2="300" stroke="rgba(239,236,230,0.38)" stroke-width="4.5"/>
      <line x1="465" y1="300" x2="478" y2="625" stroke="rgba(239,236,230,0.44)" stroke-width="5"/>
      <!-- Heping South Road -->
      <line x1="595" y1="115" x2="595" y2="595" stroke="rgba(239,236,230,0.20)" stroke-width="2.5"/>

      <!-- Secondary blocks -->
      <rect x="425" y="148" width="80" height="58" fill="rgba(200,138,75,0.14)" stroke="#C88A4B" stroke-width="1.5"/>

      {extra_layers}

      <!-- Landmark Pins -->
      <!-- 1. 人民广场 -->
      <circle cx="465" cy="177" r="9" fill="#C88A4B"/>
      <circle cx="465" cy="177" r="18" fill="none" stroke="#C88A4B" stroke-width="1.5" opacity="0.6"/>
      <rect x="505" y="142" width="168" height="44" rx="2" fill="rgba(16,19,23,0.92)" stroke="#C88A4B" stroke-width="1"/>
      <text x="518" y="162" fill="#EFECE6" font-size="16" font-weight="700" font-family="Noto Sans CJK SC">① 人民广场</text>
      <text x="518" y="179" fill="#C88A4B" font-size="12" font-family="Noto Sans Mono CJK SC">17:00 初始集结地</text>

      <!-- 2. 人民路 / 南门 -->
      <circle cx="465" cy="292" r="7" fill="{'#B55E54' if show_2018 else '#EFECE6'}"/>
      <rect x="505" y="264" width="168" height="42" rx="2" fill="rgba(16,19,23,0.88)" stroke="rgba(239,236,230,0.28)" stroke-width="1"/>
      <text x="518" y="284" fill="#EFECE6" font-size="15" font-weight="700" font-family="Noto Sans CJK SC">人民路 · 南门</text>
      <text x="518" y="300" fill="rgba(239,236,230,0.65)" font-size="11.5" font-family="Noto Sans Mono CJK SC">19:40 约300余人堵路</text>

      <!-- 3. 新华南路 -->
      <circle cx="332" cy="465" r="6" fill="{'#B55E54' if show_2018 else 'rgba(239,236,230,0.75)'}"/>
      <text x="234" y="470" fill="rgba(239,236,230,0.85)" font-size="15" font-weight="600" font-family="Noto Sans CJK SC">新华南路</text>

      <!-- 4. 解放南路 -->
      <text x="385" y="395" fill="#E2B07A" font-size="16" font-weight="700" font-family="Noto Sans CJK SC">解放南路</text>

      <!-- 5. 山西巷 -->
      <circle cx="555" cy="445" r="7" fill="{'#B55E54' if show_2018 else ('#C88A4B' if show_south else 'rgba(239,236,230,0.6)')}"/>
      <rect x="572" y="421" width="160" height="42" rx="2" fill="rgba(16,19,23,0.88)" stroke="rgba(239,236,230,0.28)" stroke-width="1"/>
      <text x="584" y="440" fill="#EFECE6" font-size="15" font-weight="700" font-family="Noto Sans CJK SC">山西巷一带</text>
      <text x="584" y="456" fill="rgba(239,236,230,0.65)" font-size="11.5" font-family="Noto Sans Mono CJK SC">19:30 医院门前聚千余人</text>

      <!-- 6. 二道桥 / 国际大巴扎 -->
      <circle cx="478" cy="538" r="8" fill="{'#B55E54' if show_2018 else ('#C88A4B' if show_south else 'rgba(239,236,230,0.7)')}"/>
      <rect x="502" y="514" width="208" height="44" rx="2" fill="rgba(16,19,23,0.92)" stroke="{'#B55E54' if show_2018 else '#C88A4B'}" stroke-width="1"/>
      <text x="514" y="534" fill="#EFECE6" font-size="15.5" font-weight="700" font-family="Noto Sans CJK SC">二道桥 · 国际大巴扎</text>
      <text x="514" y="550" fill="rgba(239,236,230,0.7)" font-size="11.5" font-family="Noto Sans Mono CJK SC">天山区核心商贸与聚居区</text>

      <!-- Compass & Scale -->
      <g transform="translate(865, 70)">
        <circle cx="0" cy="0" r="22" fill="none" stroke="rgba(239,236,230,0.25)" stroke-width="1"/>
        <polygon points="0,-16 -5,2 0,-2 5,2" fill="#C88A4B"/>
        <text x="0" y="-27" text-anchor="middle" fill="rgba(239,236,230,0.65)" font-size="12" font-family="Noto Sans Mono CJK SC">N</text>
      </g>
      <text x="36" y="652" fill="rgba(239,236,230,0.45)" font-size="12" font-family="Noto Sans Mono CJK SC">乌鲁木齐中心城区地理示意图（非等比例测量图 · 坐标据新华社及公开报道标注）</text>
    </svg>
    """


def china_svg_map(mode: str) -> str:
    """Stylized architectural vector outline of China for migration, rumor flow, or 19-province aid."""
    paths = ""
    if mode == "migration":
        paths = """
        <!-- Kashgar Shufu -> Shaoguan Guangdong (>3,000 km) -->
        <path d="M 155 245 Q 430 175 685 480" fill="none" stroke="#C88A4B" stroke-width="3.2" stroke-dasharray="10 6"/>
        <polygon points="688,484 673,476 683,466" fill="#C88A4B"/>
        <circle cx="155" cy="245" r="8" fill="#C88A4B"/>
        <circle cx="155" cy="245" r="18" fill="none" stroke="#C88A4B" stroke-width="1.2" opacity="0.6"/>
        <circle cx="685" cy="480" r="8" fill="#EFECE6"/>
        <circle cx="685" cy="480" r="18" fill="none" stroke="#EFECE6" stroke-width="1.2" opacity="0.5"/>
        <circle cx="255" cy="185" r="5" fill="rgba(122,148,168,0.85)"/>
        <rect x="40" y="266" width="180" height="44" fill="rgba(16,19,23,0.9)" stroke="#C88A4B"/>
        <text x="52" y="286" fill="#EFECE6" font-size="15" font-weight="700">新疆 · 喀什疏附县</text>
        <text x="52" y="303" fill="#C88A4B" font-size="11.5" font-family="Noto Sans Mono CJK SC">约 800 名务工青年出发地</text>

        <rect x="698" y="458" width="196" height="44" fill="rgba(16,19,23,0.9)" stroke="rgba(239,236,230,0.4)"/>
        <text x="710" y="478" fill="#EFECE6" font-size="15" font-weight="700">广东 · 韶关武江区</text>
        <text x="710" y="495" fill="rgba(239,236,230,0.7)" font-size="11.5" font-family="Noto Sans Mono CJK SC">旭日玩具厂（员工约1.6万人）</text>

        <text x="270" y="182" fill="rgba(164,192,214,0.85)" font-size="14">乌鲁木齐</text>

        <rect x="378" y="268" width="198" height="34" rx="2" fill="rgba(20,23,27,0.92)" stroke="#C88A4B"/>
        <text x="477" y="290" text-anchor="middle" fill="#E2B07A" font-size="15" font-family="Noto Sans Mono CJK SC">跨越 &gt; 3,000 KM</text>
        """
    elif mode == "pairing":
        # 19 eastern/central provinces fanning toward Xinjiang + Kashgar SEZ
        origins = [
            (745, 220, "北京/天津"), (775, 275, "山东"), (800, 330, "江苏/上海"),
            (795, 385, "浙江/福建"), (715, 480, "广东/深圳"), (725, 355, "湖北/湖南"),
            (710, 295, "河南/河北"), (815, 165, "辽宁/吉林")
        ]
        lines = ""
        for ox, oy, lbl in origins:
            lines += f'<path d="M {ox} {oy} Q {(ox+230)//2} {min(oy,210)-45} 248 205" fill="none" stroke="rgba(122,148,168,0.58)" stroke-width="2" stroke-dasharray="6 4"/>'
            lines += f'<circle cx="{ox}" cy="{oy}" r="4.5" fill="#A4C0D6"/>'
            lines += f'<text x="{ox+10}" y="{oy+4}" fill="rgba(239,236,230,0.72)" font-size="12">{lbl}</text>'
        paths = lines + """
        <circle cx="248" cy="205" r="9" fill="#C88A4B"/>
        <text x="262" y="196" fill="#EFECE6" font-size="15" font-weight="700">乌鲁木齐</text>
        <circle cx="155" cy="252" r="8" fill="#E2B07A"/>
        <circle cx="155" cy="252" r="18" fill="none" stroke="#E2B07A" stroke-width="1.4"/>
        <rect x="34" y="274" width="176" height="40" fill="rgba(16,19,23,0.9)" stroke="#C88A4B"/>
        <text x="46" y="294" fill="#EFECE6" font-size="14" font-weight="700">喀什经济特区</text>
        <text x="46" y="309" fill="#C88A4B" font-size="11" font-family="Noto Sans Mono CJK SC">2010年中央工作座谈会设立</text>
        """
    return f"""
    <svg viewBox="0 0 940 580" width="100%" height="100%" style="flex:1;">
      <defs>
        <pattern id="cgrid" width="44" height="44" patternUnits="userSpaceOnUse">
          <path d="M 44 0 L 0 0 0 44" fill="none" stroke="rgba(239,236,230,0.04)" stroke-width="1"/>
        </pattern>
      </defs>
      <rect width="940" height="580" fill="url(#cgrid)"/>
      <!-- Simplified stylized China boundary silhouette -->
      <path d="M 105 210 L 160 155 L 230 120 L 330 125 L 405 168 L 535 155 L 655 110 L 765 75 L 855 105 L 860 175 L 805 225 L 770 250 L 800 285 L 818 345 L 828 400 L 785 465 L 710 505 L 640 515 L 575 495 L 515 515 L 455 475 L 385 450 L 290 420 L 190 365 L 115 300 Z"
            fill="rgba(239,236,230,0.045)" stroke="rgba(239,236,230,0.22)" stroke-width="1.6"/>
      <!-- Xinjiang highlight polygon -->
      <path d="M 105 210 L 160 155 L 230 120 L 330 125 L 355 190 L 335 268 L 245 305 L 155 292 L 115 262 Z"
            fill="rgba(200,138,75,0.12)" stroke="rgba(200,138,75,0.48)" stroke-width="1.5"/>
      <text x="200" y="232" fill="rgba(239,236,230,0.42)" font-size="18" letter-spacing="4" font-family="Noto Serif CJK SC">新疆</text>
      <!-- Guangdong highlight hint -->
      <path d="M 650 465 L 725 458 L 748 492 L 690 512 L 645 495 Z"
            fill="rgba(122,148,168,0.18)" stroke="rgba(122,148,168,0.5)" stroke-width="1.2"/>
      {paths}
    </svg>
    """


def render_stage_html(beat: dict) -> str:
    v = beat["visual"]

    if v == "opening_title":
        return """
        <div style="text-align:center; padding: 0 110px;">
          <div class="mono" style="font-size:16px; letter-spacing:5px; color:#C88A4B; margin-bottom:24px;">HISTORICAL ARCHIVE DOCUMENTARY · 43°49′N 87°36′E</div>
          <div class="serif" style="font-size:84px; font-weight:700; letter-spacing:8px; color:#EFECE6; margin-bottom:20px;">2009 乌鲁木齐</div>
          <div style="width:120px; height:2px; background:#C88A4B; margin:0 auto 28px auto;"></div>
          <div class="serif" style="font-size:34px; font-weight:400; letter-spacing:3px; color:rgba(239,236,230,0.88); margin-bottom:36px;">“七五事件”历史回顾与多视角梳理</div>
          <div class="mono" style="font-size:16px; color:rgba(239,236,230,0.56); letter-spacing:2.5px;">2009.06.26 韶关 &nbsp;·&nbsp; 2009.07.05 乌鲁木齐 &nbsp;·&nbsp; 2010.05.14 复网</div>
        </div>
        """

    if v == "method_cards":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker" style="text-align:center; margin-bottom:14px;">DOCUMENTARY METHODOLOGY // 档案交叉核验原则</div>
          <div class="h2" style="text-align:center; margin-bottom:38px;">回到 2009—2010 公开档案，以多信源对照还原历史</div>
          <div class="grid-3">
            <div class="card">
              <div class="kicker">SOURCE 01 · 官方档案</div>
              <div class="h3">中国官方公报与电讯</div>
              <div class="body-txt">新华社电讯、新疆维吾尔自治区政府发布会、乌鲁木齐市政府紧急通告、全国人大常委会及法院公开裁定。</div>
            </div>
            <div class="card-slate">
              <div class="kicker-blue">SOURCE 02 · 国际新闻</div>
              <div class="h3">主流通讯社现场报道</div>
              <div class="body-txt">路透社、美联社、BBC、《纽约时报》、《卫报》、《泰晤士报》及《南华早报》2009 年现场采写与公开更正记录。</div>
            </div>
            <div class="card-muted">
              <div class="kicker" style="color:#BEB8AC;">SOURCE 03 · 学术文献</div>
              <div class="h3">同行评议历史与社会学研究</div>
              <div class="body-txt">《中亚研究》《东亚政策》《中国期刊》《科学》等公开发表的跨学科研究，剖析事件背后的结构性动因与长期影响。</div>
            </div>
          </div>
          <div class="mono" style="text-align:center; margin-top:34px; font-size:15px; color:rgba(239,236,230,0.55); letter-spacing:2px;">
            严格标注信源归属 &nbsp;｜&nbsp; 拒绝情绪化煽动 &nbsp;｜&nbsp; 全片不呈现血腥或冲击性画面
          </div>
        </div>
        """

    if v == "china_migration_map":
        return f"""
        <div class="split-map">
          <div class="map-panel">
            <div class="map-header">
              <span>GEOGRAPHIC LINK // 跨省劳务迁徙示意图</span>
              <span>2009.05</span>
            </div>
            {china_svg_map("migration")}
          </div>
          <div style="display:flex; flex-direction:column; gap:22px; justify-content:center;">
            <div class="card">
              <div class="badge">时间回溯 · T-10 天</div>
              <div class="h2">三千公里外的起点：<br>广东韶关旭日玩具厂</div>
              <div class="body-txt">事发工厂为港资企业旭日国际控股旗下大型代工厂，位于广东省韶关市武江区。</div>
            </div>
            <div class="grid-2" style="gap:18px;">
              <div class="card-slate" style="padding:22px;">
                <div class="kicker-blue">厂区总规模</div>
                <div class="big-num">16,000<span style="font-size:20px; font-weight:400;"> 人</span></div>
                <div class="small-txt" style="margin-top:8px;">当时全球大型玩具代工基地之一</div>
              </div>
              <div class="card" style="padding:22px;">
                <div class="kicker">2009年5月起抵达</div>
                <div class="big-num-amber">~800<span style="font-size:20px; font-weight:400; color:#EFECE6;"> 人</span></div>
                <div class="small-txt" style="margin-top:8px;">新疆喀什疏附县维吾尔族青年（18–29岁）</div>
              </div>
            </div>
            <div class="source-foot" style="margin-top:0; border-top:none;">公开信源：《中国日报》 / 广东省民族宗教事务委员会 / 《南华早报》</div>
          </div>
        </div>
        """

    if v == "shaoguan_factory_context":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">STRUCTURAL CONTEXT // 2009.05 — 06 厂区背景多源记录</div>
          <div class="h2" style="margin-bottom:28px;">跨地域劳务转移与工业流水线上的磨合困境</div>
          <div class="grid-2">
            <div class="card">
              <div class="badge">政策与就业视角</div>
              <div class="h3">沿海招工缺口与农村富余劳动力转移</div>
              <div class="body-txt">
                • 据广东省民宗委官员披露：2009 年 5 月起雇佣约 800 名新疆籍工人，以缓解沿海制造业用工短缺。<br><br>
                • 据《中国日报》与《新疆日报》报道：务工青年主要来自南疆喀什地区疏附县，多为首次离乡外出就业。<br><br>
                • 据《卫报》报道：新员工签订 1–3 年合同，月薪约 1,000–1,400 元并包食宿。
              </div>
              <div class="source-foot">信源：《中国日报》 / 广东省民宗委 / 英国《卫报》</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">实地调查与劳工观察</div>
              <div class="h3">语言隔阂、居住分隔与高强度管理压力</div>
              <div class="body-txt">
                • <b>沟通壁垒</b>：据《南华早报》实地采访，新抵达员工中能流利使用普通话者比例偏低，与当地工人分居不同宿舍区。<br><br>
                • <b>劳工条件</b>：总部位于纽约的“中国劳工观察”指出，厂区存在较低基础日薪、超时加班与严苛监工问题。<br><br>
                • <b>信任流失</b>：在缺乏有效跨文化沟通机制的封闭工厂中，日常摩擦逐渐演变为群体间的猜忌与疏离。
              </div>
              <div class="source-foot">信源：《南华早报》 / 英国《卫报》 / 中国劳工观察（China Labor Watch）</div>
            </div>
          </div>
        </div>
        """

    if v == "shaoguan_rumor_card":
        return """
        <div style="max-width:1460px; margin:0 auto; width:100%;">
          <div class="kicker">ARCHIVE FILE // 2009.06 导火索核查记录</div>
          <div class="h2" style="margin-bottom:30px;">从一则网络匿名谣言到事后警方与媒体调查</div>
          <div class="grid-3">
            <div class="card">
              <div class="mono" style="font-size:40px; color:rgba(200,138,75,0.45); font-weight:700; margin-bottom:10px;">01</div>
              <div class="h3">6 月中旬 · 谣言发帖</div>
              <div class="body-txt">据新华社与广东警方通报，一名曾在该厂工作、辞职后求职受挫的朱姓前员工，在当地网络论坛发帖编造“六名新疆籍员工强奸两名汉族女工”的不实信息。</div>
            </div>
            <div class="card-slate">
              <div class="mono" style="font-size:40px; color:rgba(140,168,190,0.48); font-weight:700; margin-bottom:10px;">02</div>
              <div class="h3">广东警方 · 调查澄清</div>
              <div class="body-txt">广东公安机关介入调查后公开宣布，未发现任何证据支持所谓强奸指控，依法拘留了该名散布谣言的前员工。</div>
            </div>
            <div class="card-muted">
              <div class="mono" style="font-size:40px; color:rgba(239,236,230,0.35); font-weight:700; margin-bottom:10px;">03</div>
              <div class="h3">7 月 8 日 · 当事女工访谈</div>
              <div class="body-txt">据新华社刊发的当事 19 岁女学徒采访，其本人表示仅是在厂区迷路误入宿舍受惊尖叫跑开，并未遭到任何性侵害。</div>
            </div>
          </div>
          <div class="source-foot" style="margin-top:26px;">档案依据：新华社 2009 年 7 月公开电讯 / 广东警方公开调查通报</div>
        </div>
        """

    if v == "shaoguan_incident_stats":
        return """
        <div style="max-width:1480px; margin:0 auto; width:100%;">
          <div class="kicker">INCIDENT RECORD // 2009.06.25 晚 — 06.26 凌晨</div>
          <div class="h2" style="margin-bottom:26px;">韶关旭日玩具厂宿舍区群体斗殴 · 官方通报数据</div>
          <div class="grid-2" style="align-items:stretch;">
            <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
              <div>
                <div class="badge">时间与处置</div>
                <div class="body-txt" style="margin-bottom:22px;">
                  • <b>冲突时段</b>：2009 年 6 月 25 日深夜至 26 日凌晨约 02:00–04:30。<br>
                  • <b>警力响应</b>：当地公安机关出动约 <b>400 名警力</b> 与防暴车辆到场平息。<br>
                  • <b>后续安置</b>：厂内新疆籍员工先移至临时安置点，于 7 月上旬迁往同集团位于广东肇庆白土镇的厂区。
                </div>
              </div>
              <div class="source-foot">信源：广东省官方通报 / 新华社</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">伤亡统计（广东官方公布）</div>
              <div style="display:flex; gap:40px; margin:14px 0 26px 0;">
                <div>
                  <div class="small-txt">遇难人数</div>
                  <div class="big-num-amber">2 <span style="font-size:20px; color:#EFECE6;">人</span></div>
                  <div class="small-txt">均为新疆维吾尔族员工</div>
                </div>
                <div style="border-left:1px solid rgba(239,236,230,0.14); padding-left:40px;">
                  <div class="small-txt">受伤总人数（含重伤 16 人）</div>
                  <div class="big-num">118 <span style="font-size:20px;">人</span></div>
                </div>
              </div>
              <!-- Proportional bar -->
              <div class="small-txt" style="margin-bottom:8px;">伤者民族构成（官方公布）</div>
              <div style="display:flex; height:32px; width:100%; border:1px solid rgba(239,236,230,0.2); overflow:hidden;">
                <div style="width:66.9%; background:#C88A4B; display:flex; align-items:center; padding-left:14px; font-size:14px; font-weight:700; color:#14171B;">维吾尔族 79 人 (66.9%)</div>
                <div style="width:33.1%; background:#7A94A8; display:flex; align-items:center; padding-left:14px; font-size:14px; font-weight:700; color:#14171B;">汉族 39 人 (33.1%)</div>
              </div>
              <div class="source-foot">注：海外流亡团体事后质疑官方死亡人数偏低，称实际伤亡更高。</div>
            </div>
          </div>
        </div>
        """

    if v == "rumor_spread_network":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">INFORMATION WINDOW // 2009.06.26 — 07.04（九天发酵期）</div>
          <div class="h2" style="margin-bottom:24px;">早期移动互联网时代的跨地域信息裂变</div>
          <!-- Abstract Timeline Flow -->
          <div class="card-muted" style="padding:20px 30px; margin-bottom:24px;">
            <div style="display:flex; align-items:center; justify-content:space-between;">
              <div style="text-align:center; width:210px;">
                <div class="mono" style="color:#C88A4B; font-size:15px;">06.26 韶关</div>
                <div class="small-txt">手机视频与传言流出</div>
              </div>
              <div style="flex:1; height:2px; background:linear-gradient(90deg,#C88A4B,rgba(239,236,230,0.35)); margin:0 16px;"></div>
              <div style="text-align:center; width:300px; padding:10px 16px; border:1px dashed rgba(200,138,75,0.6); background:rgba(200,138,75,0.08);">
                <div class="mono" style="color:#EFECE6; font-size:15px;">司法调查尚未公开的 9 天空窗</div>
                <div class="small-txt" style="font-size:14px;">境内论坛与境外网站信息急速放大</div>
              </div>
              <div style="flex:1; height:2px; background:linear-gradient(90deg,rgba(239,236,230,0.35),#B55E54); margin:0 16px;"></div>
              <div style="text-align:center; width:220px;">
                <div class="mono" style="color:#E08A80; font-size:15px;">07.04–05 乌鲁木齐</div>
                <div class="small-txt">网络社区出现集会号召</div>
              </div>
            </div>
          </div>
          <div class="grid-2">
            <div class="card">
              <div class="badge">中国官方调查与通报视角</div>
              <div class="body-txt">
                • 新华社 2009 年 8 月通报称，警方在广州查明有人向境外组织传递夸大伤亡的虚假报告。<br><br>
                • 官方指出，境外“世界维吾尔代表大会”大肆炒作韶关事件，借机煽动在乌鲁木齐发起街头抗议。
              </div>
              <div class="source-foot">信源：新华社 2009 年 7–8 月电讯</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">国际媒体引述民间与海外视角</div>
              <div class="body-txt">
                • 路透社与 BBC 报道称，部分维吾尔族民众对韶关事件后未能迅速看到涉案人员被公开追责感到不满。<br><br>
                • 海外维吾尔团体质疑官方公布的韶关死亡数字，部分网民由此呼吁于 7 月 5 日在人民广场集会要求彻查。
              </div>
              <div class="source-foot">信源：路透社 / BBC / 《纽约时报》（2009.07）</div>
            </div>
          </div>
        </div>
        """

    if v == "urumqi_map_1700":
        return f"""
        <div class="split-map">
          <div class="map-panel">
            <div class="map-header">
              <span>URUMQI SCHEMATIC MAP // 2009.07.05 · 17:00 CST</span>
              <span>人民广场初始集结</span>
            </div>
            {urumqi_svg_map("1700")}
          </div>
          <div style="display:flex; flex-direction:column; gap:20px; justify-content:center;">
            <div class="card-slate">
              <div class="badge-blue">关键地理背景 · 约 2 小时自然时差</div>
              <div class="h3">统一使用北京时间，日照滞后约两小时</div>
              <div style="display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-top:14px;">
                <div style="background:rgba(255,255,255,0.04); padding:14px; border-left:2px solid #C88A4B;">
                  <div class="mono" style="font-size:20px; color:#EFECE6;">17:00 CST</div>
                  <div class="small-txt">当地太阳时约 15:00<br>午后强日照时段</div>
                </div>
                <div style="background:rgba(255,255,255,0.04); padding:14px; border-left:2px solid #7A94A8;">
                  <div class="mono" style="font-size:20px; color:#EFECE6;">20:00 CST</div>
                  <div class="small-txt">当地太阳时约 18:00<br>夏季天色仍完全明亮</div>
                </div>
              </div>
            </div>
            <div class="card">
              <div class="badge">官方时间表起点</div>
              <div class="h3">努尔·白克力 7 月 6 日电视讲话</div>
              <div class="body-txt">北京时间 7 月 5 日下午 17:00 左右，约 200 余人在乌鲁木齐市中心<b>人民广场</b>聚集，警方迅速到场控制并带离约 70 名被指为带头者的人员。</div>
              <div class="source-foot">信源：新疆维吾尔自治区主席努尔·白克力 2009.07.06 讲话</div>
            </div>
          </div>
        </div>
        """

    if v == "urumqi_map_south_move":
        return f"""
        <div class="split-map">
          <div class="map-panel">
            <div class="map-header">
              <span>URUMQI SCHEMATIC MAP // 2009.07.05 · 17:00–19:00</span>
              <span>人流向城南扩散路径</span>
            </div>
            {urumqi_svg_map("south_move")}
          </div>
          <div style="display:flex; flex-direction:column; gap:20px; justify-content:center;">
            <div class="card">
              <div class="badge">空间转移轨迹</div>
              <div class="h3">从人民广场转向城南商业与聚居区</div>
              <div class="body-txt">人民广场人群被劝离后，示威人流逐步向南汇集至<b>解放南路</b>、<b>二道桥（国际大巴扎）</b>与<b>山西巷</b>一带。目击者向路透社与《纽约时报》描述，初始游行呈和平状态，呼喊要求透明调查韶关事件。</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">初始抗议人数：多信源对照</div>
              <div style="margin-top:10px;">
                <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                  <span class="small-txt">中国官方通报 &amp; 现场目击者估算</span>
                  <span class="mono" style="color:#EFECE6; font-weight:700;">约 1,000 人</span>
                </div>
                <div style="height:12px; background:rgba(255,255,255,0.08); margin-bottom:18px;">
                  <div style="width:12%; height:100%; background:#C88A4B;"></div>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                  <span class="small-txt">世界维吾尔代表大会（慕尼黑）声称</span>
                  <span class="mono" style="color:#A4C0D6; font-weight:700;">约 10,000 人</span>
                </div>
                <div style="height:12px; background:rgba(255,255,255,0.08);">
                  <div style="width:92%; height:100%; background:#7A94A8;"></div>
                </div>
              </div>
              <div class="source-foot">信源：新华社 / 路透社 / 《纽约时报》 / 世维会声明</div>
            </div>
          </div>
        </div>
        """

    if v == "urumqi_map_2018":
        return f"""
        <div class="split-map">
          <div class="map-panel">
            <div class="map-header">
              <span>URUMQI SCHEMATIC MAP // 2009.07.05 · 19:30–22:00+</span>
              <span style="color:#E08A80;">多点蔓延空间示意</span>
            </div>
            {urumqi_svg_map("2018")}
          </div>
          <div style="display:flex; flex-direction:column; gap:14px; justify-content:center;">
            <div class="card" style="padding:20px 24px; border-top-color:#B55E54;">
              <div class="kicker" style="color:#E08A80;">OFFICIAL CHRONOLOGY // 7 月 5 日晚关键时点</div>
              <div style="display:flex; flex-direction:column; gap:14px; margin-top:8px;">
                <div style="border-left:2px solid #C88A4B; padding-left:14px;">
                  <div class="mono" style="font-size:17px; color:#E2B07A;">19:30 CST</div>
                  <div class="small-txt" style="color:#EFECE6;">约 1,000 余人聚集在<b>山西巷</b>一家医院门前。</div>
                </div>
                <div style="border-left:2px solid #C88A4B; padding-left:14px;">
                  <div class="mono" style="font-size:17px; color:#E2B07A;">19:40 CST</div>
                  <div class="small-txt" style="color:#EFECE6;">300 余人在<b>人民路、南门</b>一带封堵道路交通。</div>
                </div>
                <div style="border-left:2px solid #B55E54; padding-left:14px;">
                  <div class="mono" style="font-size:17px; color:#E08A80;">20:18 CST</div>
                  <div class="small-txt" style="color:#EFECE6;">警方驱散控制后，暴力爆发并迅速蔓延至<b>解放南路、新华南路、大巴扎、外环路及天山区</b>多处，车辆商铺遭打砸焚毁，无辜平民遇袭。</div>
                </div>
                <div style="border-left:2px solid #7A94A8; padding-left:14px;">
                  <div class="mono" style="font-size:17px; color:#A4C0D6;">22:00 CST</div>
                  <div class="small-txt" style="color:#EFECE6;">据乌鲁木齐市长介绍，警方控制主干道与商业区，背街小巷冲突仍延续至深夜。</div>
                </div>
              </div>
              <div class="source-foot">信源：努尔·白克力 2009.07.06 讲话 / 乌鲁木齐市长吉尔拉·衣沙木丁通报 / 新华社</div>
            </div>
          </div>
        </div>
        """

    if v == "three_perspectives_escalation":
        return """
        <div style="max-width:1560px; margin:0 auto; width:100%;">
          <div class="kicker">CONFLICT ESCALATION // 冲突失控拐点 · 多信源并列</div>
          <div class="h2" style="margin-bottom:28px;">抗议何以演变为严重暴力？三方公开陈述存在根本分歧</div>
          <div class="grid-3">
            <div class="card">
              <div class="badge">中国官方与公安部门</div>
              <div class="h3">境外策动、有预谋暴力犯罪</div>
              <div class="body-txt">官方定性事件并非偶发失控，指称“世界维吾尔代表大会”从境外煽动指挥；当地公安表示有证据显示部分人员事发前两三天已从外地赴乌并提前准备作案工具。</div>
              <div class="source-foot">信源：新华社 / 乌鲁木齐市公安局（2009.07）</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">《纽约时报》现场采写</div>
              <div class="h3">目击者称投掷石块触发冲突</div>
              <div class="body-txt">《纽约时报》引述一名在场维吾尔族目击者称，示威队伍在遭警方拦截驱散过程中，部分抗议者开始向警察投掷石块，随后现场秩序彻底失控并演化为针对平民的暴力。</div>
              <div class="source-foot">信源：《纽约时报》（2009.07）</div>
            </div>
            <div class="card-muted">
              <div class="badge-gray">海外维吾尔流亡团体</div>
              <div class="h3">指称警方过度使用武力</div>
              <div class="body-txt">总部位于德国的世界维吾尔代表大会迅速发表声明，否认煽动暴力，声称示威本为和平请愿，是警方在清场时使用过度及致命武力才导致局势急剧恶化。</div>
              <div class="source-foot">信源：世界维吾尔代表大会公开新闻稿（2009.07）</div>
            </div>
          </div>
          <div class="mono" style="text-align:center; margin-top:26px; font-size:15px; color:rgba(239,236,230,0.58);">
            档案说明：因缺乏独立连续的多机位影像记录，这一转折瞬间成为此后国内外舆论分歧最集中的节点。
          </div>
        </div>
        """

    if v == "emergency_notice_comms":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">EMERGENCY CONTROLS // 2009.07.06 凌晨管控措施</div>
          <div class="h2" style="margin-bottom:26px;">交通管制紧急通告与全疆通信切断</div>
          <div class="grid-2">
            <div class="card" style="background:rgba(28,31,36,0.88);">
              <div class="mono" style="font-size:13px; color:#C88A4B; letter-spacing:2px; margin-bottom:10px;">OFFICIAL DOCUMENT // 政府通告摘录</div>
              <div class="serif" style="font-size:25px; font-weight:700; margin-bottom:16px; border-bottom:1px solid rgba(239,236,230,0.16); padding-bottom:12px;">乌鲁木齐市政府维护社会正常秩序的紧急通告</div>
              <div class="body-txt" style="font-size:18.5px; line-height:1.8;">
                “一、根据《中华人民共和国道路交通安全法》有关规定，自 <b style='color:#E2B07A;'>2009年7月6日凌晨1时至8时（北京时间）</b>，由公安机关对乌鲁木齐市部分区域实行交通管制，在交通管制区域内，任何车辆不得通行。<br>
                二、一切单位和个人均应当按照本通告要求，自觉维护社会正常秩序……”
              </div>
              <div class="source-foot">发布时间：2009 年 7 月 6 日凌晨 · 乌鲁木齐市人民政府 / 新华网</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">2009.07.05 深夜 — 07.06 凌晨同步执行</div>
              <div class="h3">新疆大范围通信与网络中断</div>
              <div style="display:grid; grid-template-columns:1fr 1fr; gap:14px; margin:18px 0;">
                <div style="background:rgba(255,255,255,0.04); padding:16px; border:1px solid rgba(181,94,84,0.45);">
                  <div class="mono" style="font-size:13px; color:#E08A80;">● OFFLINE / 受限</div>
                  <div style="font-size:19px; font-weight:700; margin-top:4px;">外部互联网访问</div>
                </div>
                <div style="background:rgba(255,255,255,0.04); padding:16px; border:1px solid rgba(181,94,84,0.45);">
                  <div class="mono" style="font-size:13px; color:#E08A80;">● OFFLINE / 受限</div>
                  <div style="font-size:19px; font-weight:700; margin-top:4px;">手机短信服务</div>
                </div>
                <div style="background:rgba(255,255,255,0.04); padding:16px; border:1px solid rgba(181,94,84,0.45);">
                  <div class="mono" style="font-size:13px; color:#E08A80;">● OFFLINE / 受限</div>
                  <div style="font-size:19px; font-weight:700; margin-top:4px;">国际长途电话</div>
                </div>
                <div style="background:rgba(255,255,255,0.04); padding:16px; border:1px solid rgba(200,138,75,0.45);">
                  <div class="mono" style="font-size:13px; color:#E2B07A;">◐ RESTRICTED</div>
                  <div style="font-size:19px; font-weight:700; margin-top:4px;">局部移动通信</div>
                </div>
              </div>
              <div class="small-txt">官方解释：切断外部网络与短信旨在阻断暴力分子串联指挥，防止谣言继续扩散并引发新的动乱。</div>
              <div class="source-foot">信源：新华社 / 路透社 / 中国移动公开说明（2009.07）</div>
            </div>
          </div>
        </div>
        """

    if v == "july6_xinhua_updates":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">MEDIA DISPATCHES // 2009.07.06 首批官方通报与外媒观察</div>
          <div class="h2" style="margin-bottom:24px;">24 小时内三次更新的官方统计与信息发布策略转变</div>
          <div class="grid-2" style="align-items:stretch;">
            <div class="card">
              <div class="badge">新华社 7 月 5 日晚—6 日连续通报（死亡人数）</div>
              <svg viewBox="0 0 640 300" width="100%" height="290">
                <!-- Gridlines -->
                <line x1="60" y1="245" x2="590" y2="245" stroke="rgba(239,236,230,0.28)" stroke-width="1.2"/>
                <line x1="60" y1="180" x2="590" y2="180" stroke="rgba(239,236,230,0.08)" stroke-dasharray="4 4"/>
                <line x1="60" y1="115" x2="590" y2="115" stroke="rgba(239,236,230,0.08)" stroke-dasharray="4 4"/>
                <line x1="60" y1="50"  x2="590" y2="50"  stroke="rgba(239,236,230,0.08)" stroke-dasharray="4 4"/>
                <text x="48" y="249" text-anchor="end" fill="rgba(239,236,230,0.45)" font-size="12" font-family="Noto Sans Mono CJK SC">0</text>
                <text x="48" y="184" text-anchor="end" fill="rgba(239,236,230,0.45)" font-size="12" font-family="Noto Sans Mono CJK SC">60</text>
                <text x="48" y="119" text-anchor="end" fill="rgba(239,236,230,0.45)" font-size="12" font-family="Noto Sans Mono CJK SC">120</text>
                <text x="48" y="54"  text-anchor="end" fill="rgba(239,236,230,0.45)" font-size="12" font-family="Noto Sans Mono CJK SC">180</text>
                <!-- Data line: (110, 241), (330, 105), (545, 76) -->
                <polyline points="110,241 330,105 545,76" fill="none" stroke="#C88A4B" stroke-width="3.5"/>
                <circle cx="110" cy="241" r="7" fill="#C88A4B"/>
                <circle cx="330" cy="105" r="7" fill="#C88A4B"/>
                <circle cx="545" cy="76"  r="8" fill="#E08A80"/>
                <!-- Labels -->
                <text x="110" y="224" text-anchor="middle" fill="#EFECE6" font-size="17" font-weight="700" font-family="Noto Sans Mono CJK SC">3人</text>
                <text x="330" y="88"  text-anchor="middle" fill="#EFECE6" font-size="17" font-weight="700" font-family="Noto Sans Mono CJK SC">129人</text>
                <text x="545" y="55"  text-anchor="middle" fill="#E08A80" font-size="18" font-weight="700" font-family="Noto Sans Mono CJK SC">156人</text>
                <text x="545" y="99"  text-anchor="middle" fill="rgba(239,236,230,0.68)" font-size="12.5">（另1,080人受伤）</text>
                <!-- X axis -->
                <text x="110" y="272" text-anchor="middle" fill="rgba(239,236,230,0.65)" font-size="13" font-family="Noto Sans Mono CJK SC">07.05 深夜</text>
                <text x="330" y="272" text-anchor="middle" fill="rgba(239,236,230,0.65)" font-size="13" font-family="Noto Sans Mono CJK SC">07.06 中午</text>
                <text x="545" y="272" text-anchor="middle" fill="rgba(239,236,230,0.65)" font-size="13" font-family="Noto Sans Mono CJK SC">07.06 22:00</text>
              </svg>
              <div class="source-foot">信源：新华社 / 中新网（2009.07.06 连续电讯）</div>
            </div>
            <div class="card-slate" style="display:flex; flex-direction:column; justify-content:space-between;">
              <div>
                <div class="badge-blue">国际媒体评论观察</div>
                <div class="h3">官方迅速介入新闻议程</div>
                <div class="body-txt" style="margin-top:16px;">
                  英国广播公司（BBC）国际频道中国事务编辑<b>陈世荣</b>在事件发生后评论称：<br><br>
                  <span class="serif" style="color:#EFECE6; font-size:21px; border-left:3px solid #7A94A8; padding-left:16px; display:block;">“为了更加可信，事发后几个小时就有视频和通稿出来，而不用等两个星期。”</span>
                  <br>
                  英国《每日电讯报》记者彼得·福斯特亦观察到，相较于 2008 年同类突发事件，当局此次以更快速度设立新闻中心并允许外媒入城采访。
                </div>
              </div>
              <div class="source-foot">信源：BBC / 《每日电讯报》（2009.07 公开评论）</div>
            </div>
          </div>
        </div>
        """

    if v == "july7_dual_tensions":
        return f"""
        <div class="split-map">
          <div class="map-panel">
            <div class="map-header">
              <span>URUMQI SCHEMATIC MAP // 2009.07.07</span>
              <span>警方隔离防线与街头疏导</span>
            </div>
            {urumqi_svg_map("july7")}
          </div>
          <div style="display:flex; flex-direction:column; gap:18px; justify-content:center;">
            <div class="card-slate" style="padding:22px 26px;">
              <div class="badge-blue">7 月 7 日上午 · 外媒走访现场</div>
              <div class="h3">维吾尔族妇女街头抗议</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.86);">据路透社、美联社与 BBC 现场报道，官方组织境外记者进入事发区域采访时，部分维吾尔族妇女及家属聚集高喊，称男性亲属在事后清查中被带走，要求当局说明去向。</div>
            </div>
            <div class="card" style="padding:22px 26px;">
              <div class="badge">7 月 7 日中午至下午 · 次生聚集</div>
              <div class="h3">汉族市民持械游行与警方阻隔</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.86);">
                • 受 7 月 5 日伤亡消息与传闻刺激，大批汉族市民持木棍、铁管上街聚集（不同西方媒体估算人数从数百人至数万人不等）。<br>
                • 据路透社与《泰晤士报》报道，警方架设路障并施放催泪瓦斯将人群阻隔在维吾尔族社区之外；市委书记栗智登上警车车顶持扩音器呼吁人群保持冷静回家。
              </div>
              <div class="source-foot">信源：路透社 / 美联社 / BBC / 《泰晤士报》（2009.07.07）</div>
            </div>
          </div>
        </div>
        """

    if v == "eurasia_g8_stabilize":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">STABILIZATION // 2009.07.07 晚 — 07.10 管控升级与高层返京</div>
          <div class="h2" style="margin-bottom:24px;">全面交管、中断 G8 外访与秩序逐步稳控</div>
          <div class="grid-2" style="align-items:stretch;">
            <div class="map-panel" style="min-height:430px;">
              <div class="map-header">
                <span>DIPLOMATIC ARCHIVE // 2009.07.08 外交行程调整</span>
                <span>L'AQUILA → BEIJING</span>
              </div>
              <svg viewBox="0 0 700 390" width="100%" height="390">
                <defs>
                  <pattern id="egrid" width="40" height="40" patternUnits="userSpaceOnUse">
                    <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(239,236,230,0.04)" stroke-width="1"/>
                  </pattern>
                </defs>
                <rect width="700" height="390" fill="url(#egrid)"/>
                <!-- Stylized Eurasia landmass hint -->
                <path d="M 45 140 L 145 95 L 330 65 L 555 85 L 650 160 L 620 285 L 520 315 L 420 265 L 310 280 L 210 235 L 115 240 L 55 195 Z"
                      fill="rgba(239,236,230,0.05)" stroke="rgba(239,236,230,0.20)" stroke-width="1.4"/>
                <!-- Flight arc Italy -> Beijing -->
                <path d="M 118 192 Q 350 85 572 192" fill="none" stroke="#C88A4B" stroke-width="3" stroke-dasharray="9 6"/>
                <polygon points="576,194 560,188 566,178" fill="#C88A4B"/>
                <!-- Nodes -->
                <circle cx="118" cy="192" r="8" fill="#7A94A8"/>
                <rect x="40" y="212" width="180" height="44" fill="rgba(16,19,23,0.9)" stroke="#7A94A8"/>
                <text x="52" y="232" fill="#EFECE6" font-size="14" font-weight="700">意大利 · 拉奎拉</text>
                <text x="52" y="248" fill="#A4C0D6" font-size="11.5" font-family="Noto Sans Mono CJK SC">G8+发展中国家峰会</text>

                <circle cx="435" cy="198" r="6" fill="#E08A80"/>
                <text x="435" y="224" text-anchor="middle" fill="#E08A80" font-size="13.5" font-weight="700">乌鲁木齐</text>

                <circle cx="572" cy="192" r="8" fill="#C88A4B"/>
                <rect x="505" y="212" width="160" height="44" fill="rgba(16,19,23,0.9)" stroke="#C88A4B"/>
                <text x="518" y="232" fill="#EFECE6" font-size="14" font-weight="700">北京</text>
                <text x="518" y="248" fill="#E2B07A" font-size="11.5" font-family="Noto Sans Mono CJK SC">07.08 胡锦涛提前回国</text>

                <text x="348" y="122" text-anchor="middle" fill="#E2B07A" font-size="13.5">国务委员戴秉国代为出席会议</text>
              </svg>
            </div>
            <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
              <div style="display:flex; flex-direction:column; gap:18px;">
                <div style="border-left:2px solid #C88A4B; padding-left:16px;">
                  <div class="mono" style="color:#E2B07A; font-size:16px;">2009.07.07 21:00 — 07.08 08:00</div>
                  <div class="body-txt" style="font-size:18.5px;">乌鲁木齐实行<b>全面交通管制</b>，大批武警与特警增援到位并实施网格化巡逻。</div>
                </div>
                <div style="border-left:2px solid #7A94A8; padding-left:16px;">
                  <div class="mono" style="color:#A4C0D6; font-size:16px;">2009.07.08</div>
                  <div class="body-txt" style="font-size:18.5px;">乌鲁木齐大规模街头冲突基本平息；据《南华早报》报道，南疆喀什等局部地区出现短暂紧张与校园封闭管理。</div>
                </div>
                <div style="border-left:2px solid rgba(239,236,230,0.45); padding-left:16px;">
                  <div class="mono" style="color:rgba(239,236,230,0.8); font-size:16px;">2009.07.10（星期五主麻日）</div>
                  <div class="body-txt" style="font-size:18.5px;">出于安全考虑清真寺一度关闭，后警方临时开放包括<b>白大寺</b>在内的两座清真寺疏导信众；礼拜后局部聚集随即被驱散。</div>
                </div>
              </div>
              <div class="source-foot">信源：中国外交部 / 新华社 / CNN / 《南华早报》 / 路透社（2009.07）</div>
            </div>
          </div>
        </div>
        """

    if v == "official_casualties_chart":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">OFFICIAL DATA ARCHIVE // 2009.07.18 — 2009.08 中国官方最终统计</div>
          <div class="h2" style="margin-bottom:24px;">乌鲁木齐“七五事件”官方伤亡与财产损失通报</div>
          <!-- 4 KPI cards -->
          <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:20px; margin-bottom:24px;">
            <div class="card" style="padding:20px 24px;">
              <div class="small-txt">总死亡人数</div>
              <div class="big-num-amber">197 <span style="font-size:20px; color:#EFECE6;">人</span></div>
              <div class="mono" style="font-size:12px; color:rgba(239,236,230,0.5); margin-top:6px;">2009.07.18 最终公布</div>
            </div>
            <div class="card-slate" style="padding:20px 24px;">
              <div class="small-txt">受伤人数</div>
              <div class="big-num">1,721 <span style="font-size:20px;">人</span></div>
              <div class="mono" style="font-size:12px; color:rgba(239,236,230,0.5); margin-top:6px;">新华社 07.18 通报</div>
            </div>
            <div class="card-muted" style="padding:20px 24px;">
              <div class="small-txt">受损机动车</div>
              <div class="big-num">627 <span style="font-size:20px;">辆</span></div>
              <div class="mono" style="font-size:12px; color:rgba(239,236,230,0.5); margin-top:6px;">含公交车 267 辆</div>
            </div>
            <div class="card-muted" style="padding:20px 24px;">
              <div class="small-txt">受损建筑物</div>
              <div class="big-num">633 <span style="font-size:20px;">处</span></div>
              <div class="mono" style="font-size:12px; color:rgba(239,236,230,0.5); margin-top:6px;">商铺及沿街设施</div>
            </div>
          </div>
          <!-- Civilian Breakdown Bar -->
          <div class="card" style="padding:24px 30px;">
            <div style="display:flex; justify-content:space-between; align-items:baseline; margin-bottom:14px;">
              <div class="h3" style="margin-bottom:0;">2009 年 8 月官方披露：156 名无辜遇害平民构成</div>
              <div class="mono" style="font-size:14px; color:#C88A4B;">另据官方通报：警方依法击毙袭击平民暴徒 12 人</div>
            </div>
            <div style="display:flex; height:40px; width:100%; border:1px solid rgba(239,236,230,0.22); overflow:hidden; margin-bottom:16px;">
              <div style="width:85.9%; background:#7A94A8; display:flex; align-items:center; padding-left:16px; color:#111418; font-weight:700; font-size:16px;">汉族 134 人（85.9%）</div>
              <div style="width:7.1%; background:#C88A4B; display:flex; align-items:center; justify-content:center; color:#111418; font-weight:700; font-size:13px;">11</div>
              <div style="width:6.4%; background:#D6CFC2; display:flex; align-items:center; justify-content:center; color:#111418; font-weight:700; font-size:13px;">10</div>
              <div style="width:0.6%; background:#B55E54;"></div>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:18px;">
              <div class="small-txt" style="display:flex; gap:26px;">
                <span><span style="color:#7A94A8;">■</span> 汉族：134 人</span>
                <span><span style="color:#C88A4B;">■</span> 回族：11 人</span>
                <span><span style="color:#D6CFC2;">■</span> 维吾尔族：10 人</span>
                <span><span style="color:#B55E54;">■</span> 满族：1 人</span>
              </div>
              <div class="small-txt" style="color:#E2B07A;">抚恤标准：由 20 万元提至 <b>42 万元/人</b>（总支出超 1 亿元）</div>
            </div>
            <div class="source-foot">信源：新华社（2009.07.18 努尔·白克力专访；2009.08 官方统计通报） / 乌鲁木齐市政府</div>
          </div>
        </div>
        """

    if v == "casualties_comparison":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">CROSS-VERIFICATION // 伤亡与拘押记录的多信源对照</div>
          <div class="h2" style="margin-bottom:26px;">不同立场与渠道在统计口径上的显著张力</div>
          <div class="grid-2" style="gap:24px;">
            <div class="card">
              <div class="badge">中国官方最终通报</div>
              <div class="h3">197 人死亡 · 1,721 人受伤</div>
              <div class="body-txt">官方始终坚持遇难与受伤者绝大多数为汉族无辜平民；医院方面当时亦对外表示约三分之二伤者为汉族。</div>
              <div class="source-foot">信源：新华社（2009.07–08）</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">英国主流外媒现场观察</div>
              <div class="h3">确认 7 月 5 日晚受害者多为汉族</div>
              <div class="body-txt">英国《泰晤士报》与《每日电讯报》等多家驻场记者及第三方学者核验指出，7 月 5 日当晚街头暴力袭击的主要受害群体确为汉族平民。</div>
              <div class="source-foot">信源：《泰晤士报》 / 《每日电讯报》（2009.07）</div>
            </div>
            <div class="card-muted">
              <div class="badge-gray">世界维吾尔代表大会（海外）</div>
              <div class="h3">估测约 600 人遇难，质疑官方低估</div>
              <div class="body-txt">世维会公开质疑中国官方公布的伤亡总数与民族构成，声称实际死亡人数约 600 人，并认为维吾尔族死伤人数被严重低估。</div>
              <div class="source-foot">信源：世维会公开声明（2009.07）</div>
            </div>
            <div class="card-muted" style="border-top-color:#7A94A8;">
              <div class="badge-blue">人权观察（Human Rights Watch）</div>
              <div class="h3">记录 43 起事后清查失踪个案</div>
              <div class="body-txt">2009 年 10 月发布专题报告，记录了 43 名维吾尔族男性据称在骚乱后数日警方大规模清查行动中失踪的个案，呼吁公开拘押名单与法律程序。</div>
              <div class="source-foot">信源：Human Rights Watch 报告（2009.10）</div>
            </div>
          </div>
        </div>
        """

    if v == "shishou_factcheck_flow":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">NARRATIVE &amp; VERIFICATION // 性质定性分歧与信息核查档案</div>
          <div class="h2" style="margin-bottom:22px;">针锋相对的政治归因与危机中的“旧照误用”案例</div>
          <div class="grid-2" style="margin-bottom:22px;">
            <div class="card" style="padding:20px 26px;">
              <div class="badge">中国官方定性</div>
              <div class="body-txt" style="font-size:18.5px;">定性为“境外遥控指挥、境内具体组织实施，有预谋、有组织的打砸抢烧严重暴力犯罪事件”，指控热比娅及“世维会”为幕后策划者。</div>
            </div>
            <div class="card-slate" style="padding:20px 26px;">
              <div class="badge-blue">热比娅与世维会回应</div>
              <div class="body-txt" style="font-size:18.5px;">热比娅本人及世维会公开否认策动或煽动暴力，声称仅支持维吾尔族民众进行和平示威与表达诉求。</div>
            </div>
          </div>
          <!-- Media Literacy Flowchart -->
          <div class="card-muted" style="padding:24px 30px; border-top-color:#C88A4B;">
            <div class="kicker">MEDIA FACT-CHECK CASE // 2009 年 7 月湖北石首旧照误用核查链</div>
            <div style="display:flex; align-items:stretch; gap:18px; margin-top:14px;">
              <div style="flex:1; background:rgba(255,255,255,0.04); padding:16px 18px; border-left:2px solid #7A94A8;">
                <div class="mono" style="color:#A4C0D6; font-size:14px; margin-bottom:6px;">STEP 1 · 2009.06.26</div>
                <div class="small-txt" style="color:#EFECE6;">中国《南都周刊》刊发<b>湖北石首群体性事件</b>现场武警列队照片。</div>
              </div>
              <div style="display:flex; align-items:center; color:#C88A4B; font-size:24px;">→</div>
              <div style="flex:1; background:rgba(255,255,255,0.04); padding:16px 18px; border-left:2px solid #B55E54;">
                <div class="mono" style="color:#E08A80; font-size:14px; margin-bottom:6px;">STEP 2 · 2009.07.06–07</div>
                <div class="small-txt" style="color:#EFECE6;">路透社、《每日电讯报》等一度误用作乌鲁木齐配图；热比娅 7 月 7 日接受半岛电视台采访时亦展示该照片。</div>
              </div>
              <div style="display:flex; align-items:center; color:#C88A4B; font-size:24px;">→</div>
              <div style="flex:1; background:rgba(255,255,255,0.04); padding:16px 18px; border-left:2px solid #C88A4B;">
                <div class="mono" style="color:#E2B07A; font-size:14px; margin-bottom:6px;">STEP 3 · 公开更正与致歉</div>
                <div class="small-txt" style="color:#EFECE6;">经查实为误用旧照后，相关外媒撤图更正；世界维吾尔代表大会代表亦就选图失误公开致歉。</div>
              </div>
            </div>
          </div>
        </div>
        """

    if v == "diplomatic_reactions":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">INTERNATIONAL RESPONSES // 2009.07 国际社会与外交表态光谱</div>
          <div class="h2" style="margin-bottom:26px;">从呼吁克制到外交摩擦：多国与国际组织公开立场</div>
          <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:20px; margin-bottom:20px;">
            <div class="card-slate" style="padding:22px 24px;">
              <div class="kicker-blue">UNITED NATIONS // 联合国</div>
              <div class="h3">秘书长 潘基文</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">敦促各方保持克制，呼吁中国采取措施保护平民，同时尊重言论、集会与信息自由。</div>
            </div>
            <div class="card-slate" style="padding:22px 24px;">
              <div class="kicker-blue">UN OHCHR // 联合国人权高专</div>
              <div class="h3">高级专员 纳维·皮莱</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">对“事发不到一天内遇害与受伤人数极高”表示担忧，呼吁依法人道对待被拘留人员。</div>
            </div>
            <div class="card-muted" style="padding:22px 24px;">
              <div class="kicker" style="color:#BEB8AC;">WASHINGTON // 美国国务院</div>
              <div class="h3">白宫与国务院声明</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">对生命损失深表遗憾，发言人凯利表示“中国当局恢复秩序、阻止暴力进一步发展很重要”，同时呼吁克制。</div>
            </div>
          </div>
          <div class="grid-2" style="gap:20px;">
            <div class="card" style="padding:22px 26px; border-top-color:#B55E54;">
              <div class="kicker" style="color:#E08A80;">ANKARA // 土耳其政府</div>
              <div class="h3">总理埃尔多安强烈批评引发外交摩擦</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">土耳其总理使用极具争议的严厉批评措辞，工贸部长一度呼吁抵制中国商品，引发中国官方与媒体强烈抗议，双边关系短期趋紧。</div>
            </div>
            <div class="card-muted" style="padding:22px 26px; border-top-color:#C88A4B;">
              <div class="kicker">SOUTH ASIA // 巴基斯坦与斯里兰卡等国</div>
              <div class="h3">定调为“中国内部事务”</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">巴基斯坦表示相关干扰因素不会动摇中巴关系；斯里兰卡强调事件属中国内政，相信中国政府有能力恢复秩序。</div>
            </div>
          </div>
        </div>
        """

    if v == "academic_analysis_cards":
        return """
        <div style="max-width:1560px; margin:0 auto; width:100%;">
          <div class="kicker">SCHOLARLY PERSPECTIVES // 2009 — 2012 同行评议学术研究摘要</div>
          <div class="h2" style="margin-bottom:24px;">超越单一导火索：海内外学界剖析深层结构动因</div>
          <div class="grid-3" style="margin-bottom:20px;">
            <div class="card" style="padding:24px 26px;">
              <div class="mono" style="font-size:12.5px; color:#C88A4B; margin-bottom:8px;">CENTRAL ASIAN SURVEY · 2009</div>
              <div class="h3">米华健（James A. Millward）</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.55); margin-bottom:12px;">美国乔治城大学历史学家</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">
                • 仅归因于外部策划或单一谣言难以解释事件规模。<br>
                • 高速城市化、跨省劳务转移文化摩擦、南北疆发展红利分配不均及表达渠道匮乏长期积累了社会焦虑。
              </div>
            </div>
            <div class="card-slate" style="padding:24px 26px;">
              <div class="mono" style="font-size:12.5px; color:#8CA8BE; margin-bottom:8px;">EAST ASIAN POLICY · 2009</div>
              <div class="h3">单伟 &amp; 陈刚</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.55); margin-bottom:12px;">新加坡国立大学东亚研究所</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">
                • 大规模区域开发显著提升基础设施，但亦伴生就业竞争加剧、语言门槛与社会融合落差。<br>
                • 相对剥夺感与既有民族政策执行的张力需要制度层面回应。
              </div>
            </div>
            <div class="card-muted" style="padding:24px 26px; border-top-color:#D6CFC2;">
              <div class="mono" style="font-size:12.5px; color:#D6CFC2; margin-bottom:8px;">THE CHINA JOURNAL · 2012</div>
              <div class="h3">托马斯·克里夫（Thomas Cliff）</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.55); margin-bottom:12px;">澳大利亚国立大学田野研究</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.88);">
                • 乌鲁木齐普通汉族与维吾尔族居民在居住、信息圈层与安全认知上存在相互交织的“不安全感”。<br>
                • 突发暴力急剧放大了双向猜忌与刻板印象。
              </div>
            </div>
          </div>
          <div class="card-muted" style="padding:16px 26px; display:flex; justify-content:space-between; align-items:center;">
            <span class="small-txt" style="color:#EFECE6;"><b>中国国内社会学与政策研究反思</b>：事后亦围绕“市场化背景下民族优惠制度、公民整合与区域治理转型”展开广泛讨论。</span>
            <span class="mono" style="font-size:12px; color:#C88A4B;">PEER-REVIEWED ARCHIVE</span>
          </div>
        </div>
        """

    if v == "law_and_sept_aftershock":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">INSTITUTIONAL AFTERSHOCKS // 2009.08 — 2009.09 立法、余波与问责</div>
          <div class="h2" style="margin-bottom:26px;">事件后两个月：武警立法、九月次生风波与地方人事调整</div>
          <div class="grid-3">
            <div class="card-slate">
              <div class="mono" style="color:#A4C0D6; font-size:15px; margin-bottom:8px;">2009.08.27 · 国家立法</div>
              <div class="h3">《人民武装警察法》通过</div>
              <div class="body-txt" style="font-size:18.5px;">第十一届全国人大常委会第十次会议表决通过，首次以法律形式明确武警部队处置暴乱、骚乱及严重暴力恐怖事件的法定职责与调动程序。</div>
              <div class="source-foot">信源：全国人大常委会公报</div>
            </div>
            <div class="card" style="border-top-color:#B55E54;">
              <div class="mono" style="color:#E08A80; font-size:15px; margin-bottom:8px;">2009.08中下旬 — 09.03 · 余波</div>
              <div class="h3">“针刺恐慌”与 9 月 3 日抗议</div>
              <div class="body-txt" style="font-size:18.5px;">医院接诊约 476 例报称扎伤（检测无病毒传播，不少为虚惊），但恐慌叠加对追责进度的焦虑，引发 9 月 3 日数千汉族市民抗议；官方公布致 <b>5 人死亡、14 人受伤</b>。</div>
              <div class="source-foot">信源：新华社 / 路透社 / 美联社</div>
            </div>
            <div class="card">
              <div class="mono" style="color:#E2B07A; font-size:15px; margin-bottom:8px;">2009.09.05 · 官员免职</div>
              <div class="h3">主政与警务负责人调整</div>
              <div class="body-txt" style="font-size:18.5px;">9 月 3 日次生抗议后两天，官方宣布免去<b>栗智</b>乌鲁木齐市委书记职务，同时免去<b>柳耀华</b>新疆维吾尔自治区公安厅厅长职务。</div>
              <div class="source-foot">信源：新华社（2009.09.05）</div>
            </div>
          </div>
        </div>
        """

    if v == "judicial_proceedings_card":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">JUDICIAL ARCHIVE // 2009.10 — 2010.02 两地刑事审判记录</div>
          <div class="h2" style="margin-bottom:24px;">韶关案与乌鲁木齐涉案审判：公开判决与程序争议</div>
          <div class="grid-2" style="margin-bottom:20px;">
            <div class="card">
              <div class="badge">广东韶关旭日玩具厂案</div>
              <div class="h3">2009.10.10 一审 · 10.28 二审维持</div>
              <div class="body-txt" style="font-size:18.5px;">
                • <b>故意伤害案</b>：韶关中院一审（广东高院二审维持）判处主犯肖建华死刑，许其琪无期徒刑，另三名被告人获有期徒刑。<br><br>
                • <b>聚众斗殴案</b>：韶关武江区法院对涉案多名汉族与维吾尔族被告人分别判处 5 至 7 年有期徒刑。
              </div>
              <div class="source-foot">信源：广东省高级人民法院 / 新华社（2009.10）</div>
            </div>
            <div class="card-slate">
              <div class="badge-blue">乌鲁木齐“七五事件”涉案审判</div>
              <div class="h3">2009 年 10 月起陆续公开宣判</div>
              <div class="body-txt" style="font-size:18.5px;">
                • 据新华社及中新社报道，2009 年 10 月起法院陆续审理数百名涉案被告人。<br><br>
                • 2009 年 11 月，<b>9 名罪犯被执行死刑</b>（据官方此前声明含 8 名维吾尔族、1 名汉族）；至 2010 年 2 月至少有 <b>26 人被判处死刑</b>。
              </div>
              <div class="source-foot">信源：新华社 / 中国新闻社（2009.10 — 2010.02）</div>
            </div>
          </div>
          <div class="grid-2" style="gap:20px;">
            <div class="card-muted" style="padding:16px 24px; border-top-color:#C88A4B;">
              <div class="small-txt"><b style="color:#E2B07A;">中国官方说明（新华社）</b>：诉讼全程使用汉语与维吾尔语双语进行，裁决前经过仔细取证与核实。</div>
            </div>
            <div class="card-muted" style="padding:16px 24px; border-top-color:#7A94A8;">
              <div class="small-txt"><b style="color:#A4C0D6;">国际人权组织质疑（人权观察）</b>：批评部分庭审周期过短、缺乏事先公告，并质疑被告人自主委托辩护律师的权利受限。</div>
            </div>
          </div>
        </div>
        """

    if v == "internet_312days_timeline":
        return """
        <div style="max-width:1540px; margin:0 auto; width:100%;">
          <div class="kicker">COMMUNICATION GOVERNANCE // 2009.07.05 — 2010.05.14</div>
          <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:24px;">
            <div class="h2" style="margin-bottom:0;">长达 312 天的新疆区域互联网与短信限制</div>
            <div class="mono" style="font-size:48px; font-weight:700; color:#C88A4B; line-height:1;">312 <span style="font-size:18px; color:rgba(239,236,230,0.65);">DAYS</span></div>
          </div>
          <!-- Progress Bar -->
          <div class="card" style="padding:30px 34px; margin-bottom:24px;">
            <div style="position:relative; height:12px; background:rgba(239,236,230,0.12); margin:16px 0 32px 0;">
              <div style="position:absolute; left:0; width:100%; height:100%; background:linear-gradient(90deg,#B55E54 0%,#C88A4B 56%,#7A94A8 83%,#A4C0D6 100%);"></div>
              <div style="position:absolute; left:0%; top:-6px; width:24px; height:24px; border-radius:50%; background:#B55E54; border:3px solid #14171B;"></div>
              <div style="position:absolute; left:56%; top:-6px; width:24px; height:24px; border-radius:50%; background:#C88A4B; border:3px solid #14171B; transform:translateX(-50%);"></div>
              <div style="position:absolute; left:83%; top:-6px; width:24px; height:24px; border-radius:50%; background:#7A94A8; border:3px solid #14171B; transform:translateX(-50%);"></div>
              <div style="position:absolute; left:100%; top:-6px; width:24px; height:24px; border-radius:50%; background:#EFECE6; border:3px solid #14171B; transform:translateX(-100%);"></div>
            </div>
            <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:18px;">
              <div>
                <div class="mono" style="color:#E08A80; font-size:16px; font-weight:700;">2009.07.05 深夜</div>
                <div class="small-txt">全疆外部互联网、手机短信与国际长途受限</div>
              </div>
              <div>
                <div class="mono" style="color:#E2B07A; font-size:16px; font-weight:700;">2009.12.28（第 176 天）</div>
                <div class="small-txt">率先恢复新华网与人民网两个官方新闻站点</div>
              </div>
              <div>
                <div class="mono" style="color:#A4C0D6; font-size:16px; font-weight:700;">2010.03.20（第 258 天）</div>
                <div class="small-txt">对前期有限开放的 32 家网站进一步扩大服务</div>
              </div>
              <div>
                <div class="mono" style="color:#EFECE6; font-size:16px; font-weight:700;">2010.05.14（第 312 天）</div>
                <div class="small-txt">自治区政府正式宣布全面恢复互联网运行</div>
              </div>
            </div>
          </div>
          <!-- Academic & Economic Impact -->
          <div class="grid-2">
            <div class="card-slate" style="padding:22px 26px;">
              <div class="mono" style="font-size:12.5px; color:#8CA8BE; margin-bottom:8px;">SCIENCE MAGAZINE · 2009</div>
              <div class="h3">《科学》：科研协作陷入停滞</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.86);">期刊专文（<i>Internet Blockade in Xinjiang Puts a Strain on Science</i>）记录，长达数月的断网使当地高校与科研机构的文献检索及国际合作严重受阻。</div>
            </div>
            <div class="card-muted" style="padding:22px 26px;">
              <div class="mono" style="font-size:12.5px; color:#C88A4B; margin-bottom:8px;">SOCIAL &amp; ECONOMIC IMPACT</div>
              <div class="h3">外贸、中小商户与居民日常</div>
              <div class="small-txt" style="color:rgba(239,236,230,0.86);">据路透社与国内财经媒体报道，当地外贸企业、电商及普通家庭被迫长期借道外省亲友代发邮件与处理业务，成为数字信息治理史上的标志性案例。</div>
            </div>
          </div>
        </div>
        """

    if v == "governance_pivot_2010":
        return f"""
        <div style="max-width:1560px; margin:0 auto; width:100%;">
          <div class="kicker">POLICY PIVOT // 2010.04 — 2010.07 新疆治理框架双重转向</div>
          <div style="display:flex; gap:18px; margin-bottom:20px;">
            <div class="card-muted" style="flex:1; padding:16px 22px; border-top-color:#C88A4B;">
              <span class="mono" style="color:#E2B07A;">2010.04 人事更迭：</span>
              <span class="small-txt" style="color:#EFECE6;">原湖南省委书记<b>张春贤</b>接替主政十余年的<b>王乐泉</b>出任新疆维吾尔自治区党委书记。</span>
            </div>
            <div class="card-muted" style="flex:1.25; padding:16px 22px; border-top-color:#7A94A8;">
              <span class="mono" style="color:#A4C0D6;">2010.05.17–19 北京：</span>
              <span class="small-txt" style="color:#EFECE6;"><b>第一次中央新疆工作座谈会</b>召开，确立“<b>跨越式发展与长治久安</b>”战略目标。</span>
            </div>
          </div>
          <div class="split-map" style="height:495px;">
            <div class="map-panel">
              <div class="map-header">
                <span>DEVELOPMENT PILLAR // 新一轮 19 省市对口援疆与喀什特区</span>
                <span>2010.05</span>
              </div>
              {china_svg_map("pairing")}
            </div>
            <div style="display:flex; flex-direction:column; gap:18px; justify-content:center;">
              <div class="card" style="padding:22px 26px;">
                <div class="badge">发展与民生投入维度</div>
                <div class="small-txt" style="color:rgba(239,236,230,0.88);">
                  • 全国 <b>19 个省市</b>启动新一轮大规模对口援疆，大规模财政转移支付投向安居工程、就业与教育。<br>
                  • 设立<b>喀什经济特区</b>，试图以高速经济开发缓解南疆结构性贫困。
                </div>
              </div>
              <div class="card-slate" style="padding:22px 26px;">
                <div class="badge-blue">治安与社会安防升级维度</div>
                <div style="display:flex; align-items:baseline; gap:12px; margin:6px 0 10px 0;">
                  <div class="big-num" style="font-size:44px; color:#A4C0D6;">40,000+</div>
                  <div class="small-txt" style="color:#EFECE6;">个公共安全监控摄像头（2010 年中乌鲁木齐）</div>
                </div>
                <div class="small-txt" style="color:rgba(239,236,230,0.84);">武警常态化巡逻、重点场所安检与基层社区网格化管理逐步制度化，奠定此后十余年治理基本格局。</div>
                <div class="source-foot">信源：新华社（2010.05 / 2010.07） / 路透社</div>
              </div>
            </div>
          </div>
        </div>
        """

    if v == "closing_reflection":
        return """
        <div style="max-width:1420px; margin:0 auto; width:100%; text-align:center;">
          <div class="card-muted" style="max-width:1060px; margin:0 auto 44px auto; text-align:left; padding:22px 30px; border-top-color:#7A94A8;">
            <div class="mono" style="font-size:12.5px; color:#8CA8BE; margin-bottom:8px;">GLOBAL CHANGE, PEACE &amp; SECURITY · 2010</div>
            <div class="small-txt" style="color:rgba(239,236,230,0.9); font-size:18px;">
              澳大利亚学者<b>迈克尔·克拉克（Michael Clarke）</b>研究指出，2009 年乌鲁木齐动荡加速了新疆议题的“国际化”，而中国国内与国际舆论场之间的信息与叙事鸿沟亦在此后进一步固化。
            </div>
          </div>
          <div style="width:90px; height:1px; background:#C88A4B; margin:0 auto 34px auto;"></div>
          <div class="serif" style="font-size:42px; font-weight:700; line-height:1.55; letter-spacing:2px; color:#EFECE6; margin-bottom:24px;">
            守住可核验的事实<br>正视不同群体的切身伤痛与制度教训
          </div>
          <div class="mono" style="font-size:16px; color:rgba(239,236,230,0.55); letter-spacing:3px;">
            ARCHIVE REFLECTION // 2009.07.05
          </div>
        </div>
        """

    if v == "end_credits":
        return """
        <div style="max-width:1480px; margin:0 auto; width:100%;">
          <div class="kicker" style="text-align:center; margin-bottom:10px;">SOURCES &amp; ARCHIVE INDEX // 本期公开参考信源索引</div>
          <div class="h2" style="text-align:center; font-size:30px; margin-bottom:28px;">2009 年乌鲁木齐“七五事件”历史回顾与多视角梳理</div>
          <div class="grid-3" style="gap:22px;">
            <div class="card-muted" style="padding:20px 24px;">
              <div class="kicker">官方公报与通讯社</div>
              <div class="small-txt" style="font-size:15px; line-height:1.75;">
                • 新华社（2009.07–2010.07 连续电讯）<br>
                • 新疆维吾尔自治区政府新闻发布会<br>
                • 乌鲁木齐市政府紧急通告与抚恤通报<br>
                • 全国人大常委会《人民武装警察法》公报<br>
                • 广东省高院及韶关中院公开裁定（2009.10）
              </div>
            </div>
            <div class="card-muted" style="padding:20px 24px; border-top-color:#7A94A8;">
              <div class="kicker-blue">国际主流媒体与机构报告</div>
              <div class="small-txt" style="font-size:15px; line-height:1.75;">
                • 路透社（Reuters）/ 美联社（AP）/ BBC<br>
                • 《纽约时报》 / 《卫报》 / 《泰晤士报》<br>
                • 《每日电讯报》 / 《南华早报》 / CNN<br>
                • 联合国新闻中心及人权高专办声明（2009.07）<br>
                • 人权观察（HRW）报告 / 中国劳工观察报告
              </div>
            </div>
            <div class="card-muted" style="padding:20px 24px; border-top-color:#C88A4B;">
              <div class="kicker">同行评议学术文献</div>
              <div class="small-txt" style="font-size:14.5px; line-height:1.75;">
                • J. A. Millward, <i>Central Asian Survey</i> 28(4), 2009<br>
                • Shan Wei &amp; Chen Gang, <i>East Asian Policy</i> 1(3), 2009<br>
                • M. Clarke, <i>Global Change, Peace &amp; Security</i> 22(2), 2010<br>
                • T. Cliff, <i>The China Journal</i> No. 68, 2012<br>
                • <i>Science</i>, "Internet Blockade in Xinjiang...", 2009
              </div>
            </div>
          </div>
          <div class="mono" style="text-align:center; margin-top:26px; font-size:13.5px; color:rgba(239,236,230,0.45); letter-spacing:1.5px;">
            本片仅基于公开可查历史档案制作 · 严禁任何形式的族群对立与暴力渲染
          </div>
        </div>
        """

    return f"<div class='h2'>{v}</div>"


def build_overlay_html(beat: dict) -> str:
    ch = CH_MAP[beat["chapter"]]
    pos_pct = max(2, min(98, int(round(beat["timeline_pos"] * 100))))
    stage_content = render_stage_html(beat)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>{COMMON_CSS}</style>
</head>
<body>
  <div class="canvas">
    <div class="frame-guide"></div>
    <!-- Layer 1: Fixed Minimal Timeline Ruler -->
    <div class="timeline-bar">
      <div class="tl-head">
        <span class="tl-date">{beat['timeline_date']}</span>
        <span class="tl-sub">{beat['timeline_sub']}</span>
      </div>
      <div class="tl-track-wrap">
        <div class="tl-line"></div>
        <div class="tl-fill" style="width:{pos_pct}%;"></div>
        <div class="tl-dot" style="left:{pos_pct}%;"></div>
        <div class="tl-ticks">
          <span>2009.05</span>
          <span>06.26 韶关</span>
          <span>07.05 乌鲁木齐</span>
          <span>07.07</span>
          <span>2009.09</span>
          <span>2010.05.14 复网</span>
        </div>
      </div>
    </div>

    <!-- Chapter Header -->
    <div class="chapter-tag">
      <div class="chapter-code">{ch['code']} // {ch['en']}</div>
      <div class="chapter-name">{ch['title']}</div>
    </div>

    <!-- Layers 2 & 3: Maps / Charts / Archival Cards -->
    <div class="stage">
      {stage_content}
    </div>
  </div>
</body>
</html>
"""


def build_thumbnail_a_html() -> str:
    """Cover Plan A: Geographic Grid + Minimal Timeline Ruler (1920x1080)."""
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{
  width:1920px; height:1080px; overflow:hidden;
  background:#1A1D21; color:#EFECE6;
  font-family:"Noto Sans CJK SC", sans-serif;
  position:relative;
}}
.serif {{ font-family:"Noto Serif CJK SC", serif; }}
.mono {{ font-family:"Noto Sans Mono CJK SC", monospace; }}
</style>
</head>
<body>
  <!-- Subtle low-opacity map grid on left -->
  <div style="position:absolute; inset:0; opacity:0.22;">
    {urumqi_svg_map("south_move")}
  </div>
  <!-- Dark gradient overlay toward right for ultra-crisp title -->
  <div style="position:absolute; inset:0; background:linear-gradient(90deg, rgba(24,27,31,0.58) 0%, rgba(22,25,29,0.88) 48%, rgba(18,21,25,0.97) 100%);"></div>
  <!-- Frame hairline -->
  <div style="position:absolute; inset:44px; border:1px solid rgba(239,236,230,0.14);"></div>
  <!-- Top right archive stamp -->
  <div class="mono" style="position:absolute; top:76px; right:88px; font-size:22px; letter-spacing:4px; color:#C88A4B;">ARCHIVE // 2009.07.05</div>

  <!-- Left-to-mid horizontal timeline ruler -->
  <div style="position:absolute; left:92px; top:270px; width:820px;">
    <div class="mono" style="font-size:20px; letter-spacing:3px; color:rgba(239,236,230,0.55); margin-bottom:26px;">HISTORICAL TIMELINE</div>
    <div style="position:relative; height:6px; background:rgba(239,236,230,0.22); margin-bottom:36px;">
      <div style="position:absolute; left:0; width:50%; height:100%; background:#C88A4B;"></div>
      <div style="position:absolute; left:4%; top:-11px; width:26px; height:26px; border-radius:50%; background:#EFECE6; border:4px solid #1A1D21;"></div>
      <div style="position:absolute; left:50%; top:-16px; width:36px; height:36px; border-radius:50%; background:#C88A4B; box-shadow:0 0 0 12px rgba(200,138,75,0.28); transform:translateX(-50%);"></div>
      <div style="position:absolute; left:96%; top:-11px; width:26px; height:26px; border-radius:50%; background:#7A94A8; border:4px solid #1A1D21; transform:translateX(-100%);"></div>
    </div>
    <div style="display:flex; justify-content:space-between;">
      <div>
        <div class="mono" style="font-size:28px; font-weight:700;">2009.06.26</div>
        <div style="font-size:20px; color:rgba(239,236,230,0.65); margin-top:4px;">广东韶关</div>
      </div>
      <div style="text-align:center;">
        <div class="mono" style="font-size:34px; font-weight:700; color:#E2B07A;">2009.07.05</div>
        <div style="font-size:22px; color:#E2B07A; margin-top:4px;">新疆乌鲁木齐</div>
      </div>
      <div style="text-align:right;">
        <div class="mono" style="font-size:28px; font-weight:700; color:#A4C0D6;">2010.05.14</div>
        <div style="font-size:20px; color:rgba(239,236,230,0.65); margin-top:4px;">312天复网</div>
      </div>
    </div>
  </div>

  <!-- Main Title Block Right -->
  <div style="position:absolute; right:92px; bottom:170px; text-align:right;">
    <div class="serif" style="font-size:132px; font-weight:700; letter-spacing:8px; line-height:1.12; color:#EFECE6;">2009 乌鲁木齐</div>
    <div style="width:180px; height:4px; background:#C88A4B; margin:28px 0 28px auto;"></div>
    <div class="serif" style="font-size:58px; font-weight:700; letter-spacing:4px; color:#D4CBBF;">72小时时间线与历史回响</div>
    <div class="mono" style="font-size:24px; letter-spacing:4px; color:rgba(239,236,230,0.52); margin-top:32px;">官方通报 · 国际报道 · 学术复盘</div>
  </div>
</body>
</html>
"""


def build_thumbnail_b_html() -> str:
    """Cover Plan B: Minimalist Archival Press Typography Collage (1920x1080)."""
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
* { box-sizing:border-box; margin:0; padding:0; }
body {
  width:1920px; height:1080px; overflow:hidden;
  background:#1D1F23; color:#EFECE6;
  font-family:"Noto Sans CJK SC", sans-serif;
  position:relative;
}
.serif { font-family:"Noto Serif CJK SC", serif; }
.mono { font-family:"Noto Sans Mono CJK SC", monospace; }
.clip {
  position:absolute;
  background:#272A2F;
  border:1px solid rgba(239,236,230,0.12);
  padding:28px 34px;
  color:rgba(239,236,230,0.22);
  filter:blur(1.2px);
}
</style>
</head>
<body>
  <!-- Subtle angled pure-typography archival press clippings (zero imagery) -->
  <div class="clip" style="top:-30px; left:60px; width:740px; transform:rotate(-4deg);">
    <div class="mono" style="font-size:18px; letter-spacing:3px; margin-bottom:10px;">XINHUA NEWS AGENCY · JULY 6, 2009</div>
    <div class="serif" style="font-size:40px; font-weight:700; line-height:1.3;">乌鲁木齐市政府发布维护社会正常秩序紧急通告</div>
  </div>
  <div class="clip" style="top:130px; right:40px; width:780px; transform:rotate(3deg);">
    <div class="mono" style="font-size:18px; letter-spacing:3px; margin-bottom:10px;">REUTERS / BBC WORLD · JULY 7, 2009</div>
    <div class="serif" style="font-size:38px; font-weight:700; line-height:1.3;">Traffic Control and Communications Restrictions in Xinjiang Capital</div>
  </div>
  <div class="clip" style="bottom:80px; left:120px; width:760px; transform:rotate(2.5deg);">
    <div class="mono" style="font-size:18px; letter-spacing:3px; margin-bottom:10px;">CENTRAL ASIAN SURVEY · VOL. 28, 2009</div>
    <div class="serif" style="font-size:36px; font-weight:700; line-height:1.3;">Does the 2009 Urumchi Violence Mark a Turning Point?</div>
  </div>
  <div class="clip" style="bottom:30px; right:80px; width:720px; transform:rotate(-3deg);">
    <div class="mono" style="font-size:18px; letter-spacing:3px; margin-bottom:10px;">MAY 14, 2010 · ARCHIVE BULLETIN</div>
    <div class="serif" style="font-size:38px; font-weight:700; line-height:1.3;">新疆维吾尔自治区宣布全面恢复互联网运行</div>
  </div>

  <!-- Dark vignette -->
  <div style="position:absolute; inset:0; background:radial-gradient(circle at center, rgba(16,18,22,0.58) 0%, rgba(16,18,22,0.90) 85%);"></div>

  <!-- Central frosted archival frame -->
  <div style="position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); width:1260px; padding:74px 90px; background:rgba(18,21,25,0.88); border:1px solid rgba(239,236,230,0.34); text-align:center;">
    <div class="mono" style="font-size:56px; font-weight:700; letter-spacing:10px; color:#C88A4B; margin-bottom:26px;">2009.07.05</div>
    <div style="width:140px; height:2px; background:rgba(239,236,230,0.35); margin:0 auto 36px auto;"></div>
    <div class="serif" style="font-size:96px; font-weight:700; letter-spacing:8px; color:#EFECE6; margin-bottom:28px;">七五事件多视角档案</div>
    <div class="mono" style="font-size:28px; letter-spacing:5px; color:rgba(239,236,230,0.68);">官方通报 &nbsp;·&nbsp; 国际报道 &nbsp;·&nbsp; 学术复盘</div>
  </div>
</body>
</html>
"""


def main():
    OVERLAYS_DIR.mkdir(parents=True, exist_ok=True)
    COVERS_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page = context.new_page()

        print(f"Rendering {len(BEATS)} transparent 1080p overlay plates...")
        for beat in BEATS:
            html = build_overlay_html(beat)
            page.set_content(html, wait_until="load")
            out_png = OVERLAYS_DIR / f"overlay_{beat['id']}.png"
            page.screenshot(path=str(out_png), omit_background=True)
            print(f"  Rendered {out_png.name}")

        print("Rendering 2 minimalist YouTube cover thumbnails...")
        page.set_content(build_thumbnail_a_html(), wait_until="load")
        page.screenshot(path=str(COVERS_DIR / "thumbnail_plan_a_map_timeline.png"), omit_background=False)
        page.set_content(build_thumbnail_b_html(), wait_until="load")
        page.screenshot(path=str(COVERS_DIR / "thumbnail_plan_b_archive_press.png"), omit_background=False)

        browser.close()
    print("All overlays and covers rendered successfully!")


if __name__ == "__main__":
    main()

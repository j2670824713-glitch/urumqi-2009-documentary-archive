# 2009 年乌鲁木齐“七五事件”历史回顾与多视角梳理（深度纪实视频档案）

> 本仓库保存一期严格基于公开可验证档案（官方公报、国际主流通讯社电讯、同行评议学术文献）制作的 1080p 历史新闻纪录片成片、中文字幕、极简封面方案、完整分镜脚本、公开信源核查表及全套可复现音视频构建代码。
>
> **合规与编辑原则**：严禁煽动族群对立，严禁使用血腥暴力或引人不适的现场画面；全片采用“四层极简纪实视觉结构”（固定时间轴层 + 2D 地理与图表层 + 历史档案文字卡片层 + 低饱和建筑/山脉远景空镜层），所有争议数据与归因均在句首明确标注原始信源。

---

## 一、成品文件索引

| 文件 | 说明 |
| :--- | :--- |
| [`output/2009_urumqi_documentary_1080p.mp4`](output/2009_urumqi_documentary_1080p.mp4) | 1920×1080 24fps 完整纪录片成片（27 分 51 秒，内置同步字幕，-14 LUFS 广播响度立体声母带） |
| [`output/2009_urumqi_documentary.zh-CN.srt`](output/2009_urumqi_documentary.zh-CN.srt) | 毫秒级同步中文 SRT 外挂字幕（可直接上传 YouTube CC 字幕轨道） |
| [`covers/thumbnail_plan_a_map_timeline.png`](covers/thumbnail_plan_a_map_timeline.png) | YouTube 封面方案 A：《地理与时间标尺》（1920×1080，极简地图 + 时间轴） |
| [`covers/thumbnail_plan_b_archive_press.png`](covers/thumbnail_plan_b_archive_press.png) | YouTube 封面方案 B：《历史报刊排版拼贴》（1920×1080，纯铅字档案质感） |
| [`docs/sources_factcheck.csv`](docs/sources_factcheck.csv) | 全部关键日期、地理坐标、公开数据与学术文献核查表（CSV） |
| [`docs/script_and_storyboard.md`](docs/script_and_storyboard.md) | 完整分镜脚本、章节分配、标题方案与制作说明 |

### 封面预览

**方案 A（推荐主选）：《地理与时间标尺》**
![Cover Plan A](covers/thumbnail_plan_a_map_timeline.png)

**方案 B：《历史报刊排版拼贴》**
![Cover Plan B](covers/thumbnail_plan_b_archive_press.png)

---

## 二、成片章节时间轴（YouTube Chapters）

可直接粘贴至 YouTube 视频简介以生成自动章节分段：

```text
00:00 开篇导语：2009年7月5日的历史坐标与档案核验方法
01:09 事件背景与导火索：广东韶关旭日玩具厂与九天信息裂变
05:50 时间线还原：7月5日集结、失控、交通通信管制与7月7日次生对峙
14:27 多方报道、官方结论、旧照核查案例、国际反响与学界剖析
20:32 后续影响与历史回响：武警立法、312天断网、2010治理转向与结语
```

---

## 三、推荐 YouTube 标题备选

1. `【历史档案】2009年乌鲁木齐“七五事件”完整复盘：从韶关导火索到十个月断网，还原改变新疆治理格局的72小时`
2. `2009.07.05 乌鲁木齐：一次跨省流言如何演变为历史转折点？多信源时间线梳理与长期影响`
3. `回到2009年7月的乌鲁木齐：公开新闻档案中的“七五事件”始末、多方叙事与后续政策转向`
4. `2009乌鲁木齐“七五事件”历史回顾：时间线、官方通报、外媒记录与学界分析`

---

## 四、可复现构建流程（Reproducible Pipeline）

本视频由 `scripts/` 目录下的 Python 管线全自动构建，依赖 `ffmpeg`、`playwright`（Chromium）、`edge-tts`、`numpy` 及 `Noto CJK SC` 字体：

```bash
# 1. 合成中文神经旁白（zh-CN-YunyangNeural）、精确字幕及原创 D 小调低沉纪录片配乐
python3 scripts/generate_audio.py

# 2. 通过 Playwright + HTML/SVG 渲染 26 张 1920x1080 透明信息图层与 2 套封面
python3 scripts/render_overlays.py

# 3. 合成四层动态画面、压制同步字幕并混音输出 1080p MP4 成片
python3 scripts/build_video.py
```

---

## 五、核心公开信源与学术索引

- **官方通报与公报**：新华社（2009.07–2010.07）、新疆维吾尔自治区政府发布会、乌鲁木齐市政府紧急通告、全国人大常委会《人民武装警察法》公报、广东省高级人民法院与韶关市中级人民法院公开裁定（2009.10）。
- **国际主流媒体与机构报告**：路透社（Reuters）、美联社（AP）、BBC、《纽约时报》、《卫报》、《泰晤士报》、《每日电讯报》、《南华早报》、联合国新闻中心、人权观察（HRW）、中国劳工观察。
- **同行评议学术文献**：
  - Millward, J. A. (2009). *Introduction: Does the 2009 Urumchi violence mark a turning point?* **Central Asian Survey**, 28(4), 347–360.
  - Shan, W., & Chen, G. (2009). *The Urumqi Riots and China's Ethnic Policy in Xinjiang.* **East Asian Policy**, 1(3), 14–22.
  - Clarke, M. (2010). *China, Xinjiang and the Internationalisation of the Uyghur Issue.* **Global Change, Peace & Security**, 22(2), 213–229.
  - Cliff, T. (2012). *The Partnership of Stability in Xinjiang: State-Society Interactions Following the July 2009 Unrest.* **The China Journal**, No. 68, 79–105.
  - *Science* (2009). *Internet Blockade in Xinjiang Puts a Strain on Science.*

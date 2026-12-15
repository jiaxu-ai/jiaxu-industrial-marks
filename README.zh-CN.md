# jiaxu-industrial-marks

[English README](./README.md)

面向 **制造业、机加工（CNC/模具）、机械臂/工业自动化、重工能源、建筑设计/施工工程（BIM/建材）以及工业软件（CAD / CAM / MES / ERP / HMI）** 的专业级 Agent Skill。

通用消费级或 SaaS Logo Skill 往往追求卡通萌态、渐变光泽和手机屏展示，落到工业与建筑现场极易产出「多齿齿轮、三尖屋顶、蓝紫电路板、无法切割的假白色挖空、16px 糊边、甚至与 ISO 3864 工厂安全警示牌撞车」的灾难成品。`jiaxu-industrial-marks` 通过 **反缝合怪设计基因组 + 参数化工程蓝图与 DXF 导出 + 五层核实 SOP** 彻底解决这一问题。

---

## 核心特性

### 1. 「反缝合怪」设计基因组与上下文隔离路由
- **6 大严格互斥的宏观世界观（`A1`–`A6`）**：
  - `A1` 工程蓝图与规格秩序（精密制造、检测仪器、BIM/PLM、工程咨询）
  - `A2` 重工体量与切角构造（重型机械、钢构总包、能源电力、五金工具、钣金制造）
  - `A3` 阳极硬件与精密仪控（**工业软件 App Icon**、CAD/CAM/MES、机械臂、CNC 设备）
  - `A4` 粗野材质与盲压克制（建筑事务所、碳材/特种新材料、混凝土/幕墙建材）
  - `A5` 多轨连续工艺线标（激光切割/焊接、表面抛光、CAM 刀具路径、流程工业）
  - `A6` 建筑人文与衬线反差（精品建筑事务所、设计驱动型营造、城市更新）
- **10 个正交形态原子（`FORM-01`–`FORM-10`）** + 网格/字体/色彩/材质原子 + **工业单字母几何构造 8 式母库**。
- **物理上下文隔离 + 机检互斥矩阵（`scripts/check_genome.py`）**：每个概念严格锁定 **1 个世界观 + 1 个主形态（最多 +1 兼容辅助）**，生成时仅读取对应单个 `archetypes/A*.md`，从底层杜绝风格串味。

### 2. SOP-A：端到端执行与五层核实闭环（`S0 → S6`）
- **L1 基因与原创核实**：防缝合预算/互斥校验、Reflex Test、零外部品牌/大师抄袭词。
- **L2 矢量与几何核实**：硬拦截活 `<text>`、嵌入 `<image>`、`<filter>`、白色假挖空；自动捕捉 `0.3°–3.0°` 歪斜近似角。
- **L3 物理制造工艺与 DXF 往返核实**：按锁定工艺底线（`cad_toolbar_16px` / `laser_etch_12mm` / `cnc_machining` / `casting_embroidery` / `cutout_stencil`）校验最小壁厚与间隙比、钣金镂空零孤岛拓扑检查，并输出 **纯 Python DXF R12** 后重新解析验证往返保真（误差 `< 0.1%`）。
- **L4 多尺度实看核实**：自动渲染 `scale-test-sheet.png`（16/24/32/64/128/256 px 浅色 CAD 界面与深色工控桌面、1-bit 纯黑/反白、灰度、模糊剪影、镜像、90°/180° 旋转、色盲模拟）。
- **L5 色度、色盲与 EHS 安全合规核实**：精确计算 OKLCH、Bradford **CIELAB D50**、APCA `Lc`、红绿色盲（Deuteranopia/Protanopia）$\Delta E_{2000}$、**ISO 3864 / GB 2893 安全标识防冲突**，硬拦截无 ICC/实体色卡背书的虚构 CMYK/RAL/Pantone 编号。
- 统一生成机器可审计凭证 **`verification-receipt.json`**（≥ 85/100 且 8 条硬门禁全过，最多 3 轮定点返修自动熔断）。

### 3. SOP-B：Pinterest / Behance 灵感蒸馏入库（`curate` 模式）
随时将私人收藏的 Pinterest 画板或 Behance 案例经 `C0 准入筛查 → C1 脱敏抽文法 → C2 强制补互斥边界 → C3 防污染回归测试 → C4 轻量归档` 安全沉淀进 Skill，零版权风险且持续进化。

### 4. 一键工业级交付包（`export_industrial_kit.py`）
- `01-vectors/`：全彩、1-bit 纯黑、1-bit 纯白、反白光渗修细版 SVG、**CAD/CNC 用 DXF R12**、矢量轮廓 PDF
- `02-blueprint/`：参数化 `geometry.json` + 同源工程蓝图构造图（`.svg` / `.png`）
- `03-app-icons/`：多分辨率 Windows `.ico`、macOS `.icns`、无透明无烤圆角 `ios-1024.png`、Android 自适应分层、`16/24px` CAD 工具栏 PNG
- `04-verification/`：`verification-receipt.json` + `scale-test-sheet.png`
- `05-spec-book/`：可切换明暗的交互式 HTML 工程规格书 + `tokens.json` + `HANDOFF.md`

---

## 安装与测试

```bash
# 方式 1：通过 skills CLI 安装
npx skills add https://github.com/jiaxu-ai/jiaxu-industrial-marks --skill jiaxu-industrial-marks

# 方式 2：克隆并软链到本机全局 Skill 目录
git clone https://github.com/jiaxu-ai/jiaxu-industrial-marks.git
ln -s "$(pwd)/jiaxu-industrial-marks/skills/jiaxu-industrial-marks" ~/.agents/skills/jiaxu-industrial-marks

# 运行完整单元与端到端回归测试
cd jiaxu-industrial-marks
python3 -m unittest discover -s tests -v
```

## 开源协议

MIT © Jiaxu AI

# 同步带轮草图生成器（Fusion）

作者 Jeremy · v1.0.0

Autodesk Fusion 附加模块，可生成可拉伸的二维闭合同步带轮齿廓草图。支持 27 个型号以及自定义节距的 HTD 参考轮槽。

## [Releases](https://github.com/000ZJM000/Fusion-TimingPulley/releases)

[下载 v1.0.0 安装包](https://github.com/000ZJM000/Fusion-TimingPulley/releases/download/v1.0.0/TimingPulleyGenerator-v1.0.0.zip) · [SHA-256 校验文件](https://github.com/000ZJM000/Fusion-TimingPulley/releases/download/v1.0.0/SHA256SUMS.txt) · [版本记录](CHANGELOG.md)

## v1.0.0 更新与校核

新增 1.5GT、T、AT、英制梯形和 RPP 共 18 个型号。27 个型号均通过离线几何和 Fusion API 桩检查。从两家供应商取得的 24 份 STEP 中，8 种型号的 23 个截面与插件同齿数轮廓进行了比较。指定品牌的制造配合仍需依据对应的轮槽图纸与公差带。

[各型号的校核范围与差异](tests/references/verification.md) · [整圈偏差和原始下载地址](tests/references/cad_audit.csv) · [9 个代表截面的叠图](tests/references/cad_overlay.png)

- 3M、5M、8M、14M、20M 现在默认按 [ISO 13050:2022](https://www.iso.org/standard/82453.html) H 型表 14 分齿数求解，按表 16 对外径作弦效应修正。选择“齿槽几何”并取消 ISO 选项，可恢复旧版可调几何。**旧版和新版并不保证可以互换**。2M 和自定义节距仍只提供旧版工程参考。
- 修正 T2.5、T5、T10、T20 的齿顶、槽底圆角对调。T2.5 的 10–12 齿会重叠，现从 13 齿起。AT 与英制仍按各自图纸的槽底基准宽度绘制。
- RPP 从同心槽底改为图 17 的局部抛物线坐标和独立 RD 圆弧。肩点按实际外径和齿顶圆角相切求解，表列位置与求解位置均在结果和 CSV 中给出，不能作为完整 ISO 公差带验证。
- 取消默认折线降级。界面调整型号时会初始化到可用范围；手动输入越界齿数会拒绝生成，不再随刷新静默改齿数。

## 支持范围

| 系列 | 型号 | 生成依据与限制 |
| --- | --- | --- |
| GT | 1.5GT、2GT、3GT、5GT | 原厂独立带齿尺寸 + 滚动共轭包络；理论无加工间隙轮槽 |
| HTD | 3M、5M、8M、14M、20M | 默认 ISO 13050 H 型分档名义轮槽，可切旧版 |
| HTD 2M | 2M | 不在上述 H 型表内，未取得可验证的轮槽图，只作工程参考 |
| HTD 自定义 | 自定义节距 | 按 5M 参考尺寸缩放，属于非标自定义几何 |
| T | T2.5、T5、T10、T20 | TransDrive N 型常规间隙名义轮槽 |
| AT | AT5、AT10、AT20 | TLDrive 轮槽参数和 MISUMI 基准核对，外径参考 Continental |
| 英制梯形 | MXL、XL、L、H、XH、XXH | ISO 5294:2012 表 2 的直齿侧轮槽，槽底圆角取表列上限 |
| RPP | RPP3M、RPP5M、RPP8M、RPP14M | ISO R 型参考重建，使用局部抛物线齿侧、分档 RD、相切肩点 |

GT 的 1.5、2、3、5 表示毫米节距。GT2、GT3 等是产品代际，各型号使用独立尺寸。

## 梯形和 R 型轮槽的尺寸基准

T、AT、英制梯形和 RPP 的节距与轮槽参数由型号决定。结果页和 CSV 标明尺寸依据、实际槽口弦宽和轮槽参数。梯形族输出相切直线及圆弧，RPP 齿侧输出精确的二次抛物线，以等值三次 NURBS 写入 Fusion。槽口构造线测量实际槽口弦宽。

- T 的基准槽宽取槽口，AT 和英制梯形取槽底，两者都按轮槽图的未倒圆基准交点计算。[TransDrive N 型图纸](https://meggroup.com.au/wp-content/imported/media/meg/media/file/TransDrive_Timing_Belt_Catalogue.pdf#page=62) · [TLDrive AT 图纸](https://teliandrive.com/products/synchronous-timing-pulley-tooth-profiles-guide/) · [MISUMI AT 基准](https://us.misumi-ec.com/pdf/fa/2019/2019_US_1384-1386.pdf#page=1) · [Continental AT 外径表](https://www.tyma.eu/pdf/contitech-conti-synchrodrive-de-en.pdf#page=23) · [ISO 5294:2012 表 2](https://preview.sist.si/sist-preview/56003/86677ea4519e4cecb685f0db6a2f74f6/ISO-5294-2012.pdf#page=8)
- RPP 按 ISO 13050:2022 R 型表 18、23 选取节顶距、槽深、抛物线参数和口部圆角，以名义轮槽重建几何。不同轮径、厂牌的制造配合需要另行核对。[ISO 13050:2022](https://www.iso.org/standard/82453.html) · [Pirelli 抛物线轮槽专利](https://patents.google.com/patent/US4696665A/en)

## GT 数据与方法

原厂资料见 [Gates Unitta GT 目录](https://www.unitta.co.jp/data/support/pdf/cat-b02-14/cat-b01-20_P014_087.pdf)印刷页 42、46、50、54，滚动包络法见 [Gates US4515577A 专利](https://patents.google.com/patent/US4515577A/en)。

1.5GT 采用 1.50 mm 节距、0.230 mm 节线差、0.56 mm 带齿高和 0.12、0.76、0.42 mm 三段圆弧半径。齿侧圆弧圆心横向偏移为 0.31 mm。当前理论包络支持 **20–400 齿**。原厂的小齿数带轮另有产品规格。[1.5GT 带齿图](https://www.unitta.co.jp/data/support/pdf/cat-b02-14/cat-b01-20_P014_087.pdf#page=29) · [1.5GT 原厂带轮尺寸表](https://www.unitta.co.jp/products/industry/pulley/standard/1_5gtpully)

以下是 2GT、3GT、5GT 建模输入，单位 mm。三个型号沿用表中的 `b` 作为平段宽度。原厂图中与这三个 `b` 值对应的标注是齿侧圆弧圆心的横向偏移，包络齿侧应作为理论参考。 [Gates Unitta GT 带齿图](https://www.unitta.co.jp/data/support/pdf/cat-b02-14/cat-b01-20_P014_087.pdf#page=33)

| 型号 | 节距 p | 根部圆角 R1 | 齿侧圆弧 R2 | 齿顶圆弧 R3 | 齿间平顶宽 b | 带齿高 h | 节线差 PLD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2GT | 2 | 0.15 | 1.00 | 0.555 | 0.40 | 0.75 | 0.254 |
| 3GT | 3 | 0.25 | 1.52 | 0.850 | 0.61 | 1.14 | 0.381 |
| 5GT | 5 | 0.51 | 2.54 | 1.370 | 1.03 | 1.93 | 0.5715 |

- 节圆直径 `Dp = p × z / π`，外圆直径 `Do = Dp − 2 × PLD`。
- 先按原厂圆弧尺寸和相切条件构造带齿，再让带齿的节线相对节圆作无滑动滚动，求其扫掠的轮槽包络。
- 随齿数重新求共轭曲线；不缩放另一节距的齿形，不用任意圆弧替代齿侧。
- 输出包含受容差控制的曲线离散。结果记录离散容差、计算方法与资料来源。
- 当前模型无加工间隙，未包含原厂制造公差、材料变形、安装张力或动态补偿；这不是原厂制造轮槽认证。

GT 模式固定节距和带齿参数。2GT、3GT、5GT 的界面范围分别为 12–400、14–400、18–400 齿。各型号的软件齿数范围取决于轮廓可行性。无法形成有效齿顶或轮廓的输入会被拒绝。

具体共轭公式（`Rot` 表示二维旋转）：设带齿边界为 `(x(a), d(a))`，`d` 从带齿根面向轮心为正，`R = pz/(2π)`、`u = PLD`，则

```text
Q(a,t) = Rot(t) · (x(a) + R·t, R − u − d(a))
det(∂Q/∂a, ∂Q/∂t) = 0
t = [−(u+d)·d′/x′ − x] / R
```

当源边界为圆弧 `(cx+r cos a, cd+r sin a)` 时，滚动角解析化为 `t = [(u+cd) cot a − cx] / R`。程序修剪隐藏的折返分支，按每个真实光滑分支的共轭坐标和解析端点切线构造三次 NURBS。分支内部仅使用单重节点，保持一阶、二阶导数连续；保留真实分支交界和槽底端点。

样条误差通过 `|理论曲线−样条| ≤ |理论曲线−弦| + |样条−弦|` 控制。第一项由二阶导数界 `M·Δa²/8` 控制，第二项用三次 Bezier 控制多边形给出界限；自动模式按需细分以满足默认 0.001 mm 上限。固定点数模式保留输入点数并报告所得界限。另使用极角导数的 Bernstein 符号界防止插值产生折返或相邻齿槽重叠。公式及实现见 `lib/tpg/gt.py` 和 `lib/tpg/spline.py`，无需 SciPy 等运行时依赖。

在 12–400 齿扫描中，2GT 全部通过，3GT 的 12/13 齿、5GT 的 12–17 齿因当前理论模型产生欠切/悬垂分支而拒绝。这些是求解器适用边界，不能解读为原厂产品不存在这些齿数。

## 使用

解压 `TimingPulleyGenerator-v1.0.0.zip`。在 Fusion 的“脚本和附加模块”（Shift+S）中添加解压得到的 `TimingPulleyGenerator` 文件夹，并在“附加模块”页运行。插件按钮位于“实体 → 创建”和“草图 → 创建”。

更新已有安装时，先停止旧版，再用新版文件更新原安装目录并重新运行。启动日志中的入口和核心库版本均应为 v1.0.0。

1. 选择齿形系列、型号和齿数。
2. 可选放置平面/已有草图及圆心点；未指定时使用当前草图或 XY 平面原点。
3. 在结果页核对尺寸和模型范围，再生成草图。
4. 默认保留同名草图并递增命名；勾选覆盖时，新轮廓生成成功后才删除旧草图。

添加到已有草图时只固定新生成的曲线。构造圆、槽宽线、中心线及文字标注均可选。

## GT 可调采样与连续曲线

在“齿槽几何”页选择 **GT 采样方式**：

| 方式 | 可调项 | 行为 |
| --- | --- | --- |
| 按误差自动采样（默认） | GT 曲线误差上限，默认 0.001 mm | 自动分配点数，保持所选误差上限 |
| 指定每齿采样点数 | 9–513 的奇数，初值 33 | 每个完整齿槽含两端和槽底；保留各包络分支连接点，结果报告所得误差上界 |

点数越少越快、误差越大；固定点数模式不会暗中增加点数来满足另一项误差设置。两种模式都从同一共轭公式计算采样坐标。

“输出选项”的 **GT 连续光滑曲线（推荐）** 默认开启：每个真实光滑分支写成一条 C2 三次 NURBS，齿顶保持精确圆弧。内部采样点用于插值精度，不再成为折角，因此不会按采样点分割拉伸侧壁。分支交界仍可能有少量真实接缝。

v0.7.0 将折线包装为样条，却保留了三重内部节点和每个折角，拉伸仍会分面；v0.8.0 已替换该路径。以 2GT、20 齿为例，使用 120 条光滑分支曲线和 20 段外圆弧，而非 1540 段采样折线。增加插值点不会为每个采样点增加独立草图曲线。

固定样条不能直接拖动控制点编辑。关闭推荐选项时才输出旧式折线。连续曲线写入失败会撤销本次生成，保留原草图，不自动退回折线。更新插件后请用新版重新生成草图并重新拉伸，已有旧实体不会仅因更新插件而改变。

写入已有草图时，按 [Autodesk 的延后计算要求](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Sketch_isComputeDeferred.htm)先回退时间线到草图后方，批量写入后恢复计算和原时间线位置；无法安全回退时保留普通计算方式。新增曲线不再逐段触发已有草图的重算。完成弹窗显示实际生成秒数，文本命令日志另记录写入、重算、轮廓识别各阶段耗时。

## 既有保护措施

- 不再通过悄悄缩小圆角、采用默认角度或忽略微小改动来伪造成功。
- 校验非有限数值、无效表达式、整数齿数及不可行的相切约束；修复非标节距错误缩放角度。
- 修复系列切换未刷新型号、Fusion 角度单位判断、零圆角导出及 CSV 特殊字符转义。
- 失败时清理本次添加的曲线，折线回退前移除残余精确曲线；保留旧草图与原有曲线约束。
- 修复选中圆/圆弧后圆心落到原点、偏移圆心文字标注及新旧 Fusion 文字高度 API 兼容。
- 移除未经完整校核的“标准符合”“完整啮合通过”表述；HTD 的尺寸比较不再冒充齿廓认证。

## 验证

在插件根目录运行以下命令。

```powershell
python -B tools/check_profiles.py --ui
python -B tools/check_profiles.py
python -B tests/test_geometry.py
python -B tests/test_dryrun.py
python -B -m unittest discover -s tests -p "test_*.py" -v
```

测试覆盖各系列闭合轮廓、Fusion 写入路径、型号切换、固定节距和参数导出，还检查 GT 理论曲线误差、C2 连续性和极角单调性。

离线测试验证几何、共轭关系和 API 桩行为，不能代替 Fusion 实机的草图求解或带轮实物配合验证。

许可：[MIT](LICENSE)。

# QA Rubric（确定性校验 + 人工目检）

校验分两层：脚本给出的**机器判定**（可重复、作为闸门）与 Agent / 人工的**目检判定**（只做补充）。任何机器 fail 都必须走修复分支，不允许 `--skip-qa` 直接安装。

## 1. 抽帧阶段（`inspect_frames.py`）

| 检查项 | 阈值 | 等级 |
| --- | --- | --- |
| 帧文件齐全 | 数量 == 该行帧数，文件名 `00.png`…，无缺无多 | fail |
| 帧尺寸 | 192 × 208 | fail |
| 像素模式 | RGBA | warn |
| 内容覆盖率（alpha > 8 的像素占比） | 0.02 – 0.97 | fail（过空 / 背景没抠掉） |
| 角色被裁切 | alpha bbox 不能触到格子边界（x=0/y=0/x=191/y=207） | fail |
| 残留纯键色不透明像素 | > 1000 px | fail |
| 残留半透明键色毛边 | > 1000 px fail；> 150 px warn | fail / warn |
| 键色溢色（可见像素朝键色偏色，G−max(R,B) 或对应轴 > 20） | > 120 px/帧 fail；> 20 px warn | fail / warn |
| 描边绿边 / 键色毛边（不透明边缘像素仍偏键色） | > 40 px/帧 fail；> 6 px warn | fail / warn |
| 孤立杂点（< 24 px 的连通域累计像素） | > 24 px fail；> 0 warn | fail / warn |
| 行内内容高度 / 宽度一致性 | 任一帧偏离中位数 > 45% | warn |
| 行内水平中心漂移 | > 64 px | warn |
| 奔跑行脚部动作（`running-right` / `running-left`）：脚部剪影帧间 XOR/union 中位数 `foot_motion`、脚部质心水平摆幅 `foot_shift` | `foot_motion` < 0.12 或 `foot_shift` < 8 px → fail；`foot_motion` < 0.22 或 `foot_shift` < 10 px → warn（脚没迈步、原地滑行） | fail / warn |
| strip 排布校验（每列内容量 ≥ 20% 中位数；等分边界 ±0.6% 宽度的内容占比 ≤ 12%） | 不过 → 该行 fail（帧没铺满画幅宽度 / 挤在一起 / 跨格） | fail |

画幅比例（如 3:1 宽幅 vs 理论 `帧数*192:208`）只记录在 `frames.json`，不单独判 fail；真正决定能否正确切帧的是上面的排布校验。

抠图流程（`petlib.key_out_chroma`）：距离键色的软 alpha 渐变（宽渐变覆盖抗锯齿混合像素）→ 按 `pixel = a*fg + (1-a)*key` 反解前景色 → **despill 溢色抑制**（键色主通道被压回参考通道：绿键 `G = min(G, max(R,B))`，品红键同时压 R/B）→ 清孤立杂点。宽渐变 + despill 是消除描边「绿边 / 毛边」的关键：旧算法窄渐变会让混合像素保持不透明并保留键色偏色。

抽帧阶段 fail（抠图失败、排布校验不过）会写入 `decoded/frames.json` 的 `status: "failed"`，`inspect_frames.py` 会把它作为该行 issue 带出。

## 2. 拼表阶段（`validate_atlas.py`）

| 检查项 | 等级 |
| --- | --- |
| atlas 存在，尺寸 1536 × 1872，模式 RGBA | fail |
| 已用格子非空（覆盖率 ≥ 0.5%） | fail |
| 已用格子与 `decoded/frames` 对应帧像素完全一致 | fail |
| 未用格子（col ≥ 帧数）alpha 全为 0 | fail |
| `atlas.png` 与从帧重新拼装的结果一致（防过期 atlas） | fail |
| 每行帧数、`frames.json` 记录存在 | fail |
| 镜像派生的 `running-left` 与 `running-right` 的镜像基本一致（> 2% 像素偏差才告警） | warn |
| 抽帧时 strip 排布校验 `layout.ok == false` | fail |
| 抽帧时透明化比例 < 5%（chroma key 可能错误） | fail |

机器判定输出写入 `qa_report.json`：`valid`、`failed_rows`、`warned_rows`、逐行 `issues/warnings`。`package_custom_pet.py` 只在 `valid == true` 且 atlas 哈希与 QA 时一致时才允许打包。

## 3. 人工 / Agent 目检（`contact_sheet.png` + `videos/`）

机器判定只能保证「结构正确、透明干净」，下列问题必须看预览图/动画判断：

- **角色一致性**：9 行里是同一个角色（配色、比例、道具、眼睛数量都没变）。
- **动作可读性**：每行看动画能明显看出是 idle / 跑 / 挥手 / 跳 / 沮丧 / 等待 / 忙碌 / 审阅。
- **奔跑步态**：左右跑动必须能看出双腿前后交替迈步、抬脚、身体轻微起伏和手臂反摆；不能只是双脚并拢来回滑行或上下抖动。
- **帧间连续性**：没有突然跳变、抖动、左右翻转、忽大忽小；循环行首尾衔接自然。
- **地面基线**：除 `jumping` 行外，角色不应整帧上下漂浮。
- **方向正确**：`running-right` 朝右、`running-left` 朝左。
- **残留杂质**：没有文字 / 分镜线 / 背景残块 / 速度线 / 阴影。
- **裁剪**：没有缺手缺脚、没有帧重叠到邻格。

目检发现但机器没抓到的问题（例如角色变形、动作看不懂），仍然走修复分支：手工把该行加入修复队列（`queue_pet_repairs.py` + 对应 `qa_report.json` 里的 issues，或在 `--note` 里描述）。

## 4. 修复轮次约定

- 每轮修复 `attempt += 1`，旧 strip 归档到 `imagegen/history/`，该行解码帧被删除（atlas 会因此变 stale，必须重新 compose）。
- 最多自动修复 3 轮；第 4 轮仍失败时，停止并汇报：列出失败行、每轮 issue、以及建议（换参考图 / 重写角色描述 / 更换 chroma key）。
- 修复时只重生成失败行，其他行保持不动。

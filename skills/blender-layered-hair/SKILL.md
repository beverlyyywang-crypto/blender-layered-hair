---
name: blender-layered-hair
description: 按照片或三视图设计和修复 Blender 分层发型。用于发型参考图生图、白模转面、手绘引导线、Hair Curves 梳理、AnyHair 网格转换，以及排查发缝僵硬、耳侧折角、背面穿插、加长断层、发尾不尖或视口丢发。适合韩系羽毛层次长发和类似披发的制作与检查。
---

# 将造型参考转成可编辑的分层发丝

根据用户要求选择入口。只要参考图就完成参考板。要做模型就继续到可编辑场景与验证。修现有模型先读工程，保留其头型、脸和已通过的分区，不擅自换成示例。若缺 Blender 或缺必需输入，说明实际完成的范围。

## 工作顺序

1. **确认参照**。区分照片可见细节、推定背面和用户新增要求。读 [参考图流程和提示词](references/reference.md)，按选稿、同板三视图、局部补盲的顺序生成。已有够用的图就直接标注。无标尺只报告相对比例，不把图像像素直接写成毫米。
2. **固定比较基准**。记下软件版本、场景单位、发型对象类型、修改器、基准帧和相机。先另存，保留导线母版。变化前输出对照图。用户只要求改发型时不要改动脸型、妆容或身体。
3. **定剪影**。读 [建模手册](references/modeling.md)。先做头顶和发际，再做侧面枕骨与肩部分流，最后检查后视底线。确定外轮廓后再分出刘海、耳前细发、脸周层和背部羽毛层。外层从根部连续生长，避免半途贴片。
4. **明确分区和参数**。先列本轮会动的对象和原因。遇到加长、侧层缺失或背面接缝，读 [加长 100 mm 案例](references/case.md)。区分发丝弧长、端点垂直落差、束宽和单丝半径。一次只改一个主要因素。
5. **生成与检查**。能手工梳理就沿用现有工作流。已有普通 POLY 导线或需要独立练习时用下方脚本。先少量子丝，再加密，最后处理材质和飞丝。查 [避坑与验收](references/diagnosis.md)，按正、侧、背、后斜和俯视复查，再放大发缝、耳旁与梢端。
6. **交付**。保存独立版本，重新打开确认对象和材质。交付实际完成的参考图、可编辑场景、预览和改动记录，列明未验证的角度、动态和碰撞。公开分享前移除个人素材、无授权资产、绝对路径和凭据。

## 运行配套脚本

以下路径相对本 SKILL.md 所在目录。可把 `-P` 后的路径换成脚本绝对路径，在项目输出目录运行。用 Blender 自带 Python 和 NumPy，勿用系统 Python 直接运行。输出文件须采用新名字。先确认 Blender 可执行文件和可用内存。

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/groom.py -- --demo --zones --out study.blend
blender -b --disable-autoexec study.blend --python-exit-code 1 -P scripts/audit.py -- --out study.json
blender -b --disable-autoexec study.blend -o "//rear-####" -f 1
```

- [groom.py](scripts/groom.py) 的 `--demo` 仅在空白后台实例生成七区后发练习，含正交后视相机与灯。`--zones` 显示分区色，去掉它用茶棕发丝材质。默认每区 48 条导线 × 36 根，共 12,096 根。示例不含角色、前发或绑定。渲染输出可能覆盖同名帧，选择新的前缀。
- 对自己的场景，在普通 Curve 对象中画从根到梢的开放 POLY 样条，每条至少 4 个不同的点。物体名用 `Guide ` 加分区名，例如 `Guide Fringe`。先确认无重复相邻点、已放好世界位置、无依赖修改器的形变。对副本运行下方命令。仅读取原始控制点和物体世界矩阵。脚本保留导线，另建静态 `Fiber ` 对象。不要重复在生成结果上运行。
- `--children` 设每条导线的发丝数，`--radius` 为中段半径 mm，`--spread` 为横向离散尺度 mm，`--cut` 为最大截短比例，`--seed` 固定随机变化。先用小数目验证，不要把导线束宽当单丝粗细。

```sh
blender -b --disable-autoexec guides.blend --python-exit-code 1 -P scripts/groom.py -- --out pass01.blend --children 24 --radius 0.035 --spread 3.2 --cut 0.09 --seed 9274
```

[audit.py](scripts/audit.py) 只读当前场景原生 CURVES，含隐藏区。JSON 中三元数组依次是 P05、P50、P95。默认世界 Z=0，也可在 `--out report.json` 后加 `--origin-mm 1500` 指定基准高度。检查以下字段。

|字段|含义与处理|
|---|---|
|source / viewport|源根数与当前后台视图层求值根数。结合 visible、hide_render 和修改器检查，不等于最终渲染数|
|length_mm / tip_drop_mm|源控制折线弧长与基准面到最后一点的有符号落差，已计世界变换，默认根在前|
|local_mid_radius_mm / local_tip_radius_mm|有点域半径才记录，未乘物体缩放。检查 world_axis_scales 和下游节点|
|zero_segments / turn_p99_deg / turn_max_deg|找零长段和局部突弯。按相近采样间距比较，用 sharpest_source_point 定位对象内从零起算的点索引|

统计不包含修改器变形后的坐标。报告仅用于定位，不能证明无穿插或已达到参考图效果。

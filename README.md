# Blender 层次发型工坊

**从两张参考照开始，做出能分区修改、能逐层检查的长发。** 一个中文 Agent Skill，附带 Blender 后台脚本。适合做带空气刘海、耳前碎发、脸周内扣与背部羽毛层的披发，也可以只用它排查已有工程。

[开始使用](skills/blender-layered-hair/SKILL.md) · [参考图提示词](skills/blender-layered-hair/references/reference.md) · [建模手册](skills/blender-layered-hair/references/modeling.md) · [加长案例](skills/blender-layered-hair/references/case.md) · [排错表](skills/blender-layered-hair/references/diagnosis.md)

<table>
<tr><td width="32%"><img src="docs/zones-1.jpg" alt="脚本在 Blender 中生成的七区后发结构示意，青色短层、橘色中层、紫色长底与粉色侧缘"></td>
<td valign="top">

### 先看发流，再看发量

右侧耳边突然拐弯，先隔离耳前细发和耳后主束。背后像贴了几层，先看外层从哪里长出来。加长后发尾出现接缝，先看不同长度的发丝在哪儿结束。

左图是随附示例的真实 Cycles 分区渲染。青色为上层，橙红为中下层，紫色为长底和过渡，粉色为侧缘。用不同颜色观察层与层之间的覆盖。

图中只有后发练习，使用每条导线 135 根子丝、5 mm 离散尺度。默认预览更稀疏。

</td></tr>
</table>

## 用法一 · 在 Codex 里调用

将仓库中的 [blender-layered-hair](skills/blender-layered-hair) 整个子目录放到项目的 `.agents/skills/` 下。最终路径应为 `.agents/skills/blender-layered-hair/SKILL.md`。也可以把这个子目录交给支持 Agent Skills 的客户端安装。重新载入技能列表后，附上自己的素材并试试下面的请求。

> 用 $blender-layered-hair 从这两张发型照片做白模三视图。先锁定正面刘海和侧面别耳，再给出两个推定的背面方案，暂时不要建模。

> 用 $blender-layered-hair 检查我提供的 Blender 工程，保留脸周和头顶，把长底发尾的中位落差增加 100 mm。分别处理侧边层次与发尾断层，另存并对比背面和后斜视图。

图像生成需要客户端提供生图能力，模型操作需要能运行 Blender 并访问工程。提示词可以单独使用。AnyHair 只在已有多边形发束且希望转换时选用。

## 用法二 · 直接运行 Blender 示例

已在 Windows 上用 Blender 4.5.15 LTS 和 5.3.1 测试生成及读回。使用 Blender 自带的 Python 和 NumPy。以下命令在仓库根目录运行，输出到新建的练习目录。

```sh
mkdir practice
blender -b --factory-startup --python-exit-code 1 -P skills/blender-layered-hair/scripts/groom.py -- --demo --zones --out practice/study.blend
blender -b --disable-autoexec practice/study.blend --python-exit-code 1 -P skills/blender-layered-hair/scripts/audit.py -- --out practice/study.json
blender -b --disable-autoexec practice/study.blend -o "//rear-####" -f 1
```

在 Windows PowerShell 中，如果 `blender` 不在 PATH，把命令开头的 `blender` 换成 `& "你的安装目录\blender.exe"`。渲染耗时取决于设备。重复测试请换输出目录，避免渲染帧被覆盖。

- 默认生成 7 组、12,096 根静态 Hair Curves。去掉 `--zones` 生成茶棕材质。复现上图的密度可在 `--zones` 后加 `--children 135 --spread 5`。
- 打开 study.blend，按小键盘 0 切换相机，按 F12 看材质。大纲中逐个隐藏 `Fiber 22 Side` 和 `Fiber 23 Transition`，观察侧边弧度和长底衔接的变化。
- 换成自己的普通 POLY 导线时，按 [输入约定和参数](skills/blender-layered-hair/SKILL.md) 操作。脚本不直接从照片重建整头发型，不包含自动绑头皮、动力学或碰撞求解。
- 已有工程可直接运行第二条 Blender 命令，把输入换成该工程路径，输出换成新的 JSON。报告按对象列出落点、弧长、半径、异常折角和源数量。

## 这个案例怎样处理断层

一次加长练习中，背下层发尾的中位落差约 282.5 mm，长底约 392.0 mm。中间加入落差中位数约 348.8 mm 的过渡束，再单独改变侧边发束的外扩高度。两个动作分别处理长度分布和左右轮廓。具体区间和测量局限见[案例](skills/blender-layered-hair/references/case.md)。

## 许可

原创文档、脚本和演示图按 [MIT](LICENSE) 发布。仓库不包含人物原图、个人工程、第三方插件与模型。Blender、[AnyHair](https://github.com/baitouwuya/any-hair) 和自行取得的素材依各自许可使用。

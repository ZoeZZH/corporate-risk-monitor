# Portfolio Materials / 作品集材料

本目录整理用于作品展示与面试说明的材料。所有内容基于当前仓库真实架构和本地演示模式，不虚构截图、准确率或真实业务成果。

## 材料清单

| 文件 | 用途 |
|---|---|
| [`screenshots/README.md`](screenshots/README.md) | 实际运行截图清单、数据性质和重拍步骤 |
| [`architecture.md`](architecture.md) | 基于真实项目架构的 Mermaid 流程图 |
| [`legacy-vs-ai.md`](legacy-vs-ai.md) | 旧版 Playwright 脚本与新版 AI 分析工具对比 |
| [`design-tradeoffs.md`](design-tradeoffs.md) | 开发问题、设计取舍、改进方案与已修复案例 |
| [`demo-video-script.md`](demo-video-script.md) | 60–90 秒演示视频脚本 |
| [`resume-descriptions.md`](resume-descriptions.md) | 中英文简历项目描述 |

## 数据性质约定

- 截图和视频脚本优先使用演示模式。
- 演示企业「云澜智造科技有限公司」及其 13 条舆情样本均为虚构。
- `example.com` 链接仅用于展示链接字段，不可用于事实核验。
- 预置单条分析与预置综合报告是明确标记的教学示例，不是实时 AI 生成结果。
- 规则打标结果只称为候选线索，不描述为已证实风险事件。

## 展示建议

1. 先展示「舆情监控」Dashboard，说明统计口径与候选线索表述。
2. 再展示一条展开的 AI 详情，说明主体消歧、证据片段与会计关注事项。
3. 切换到「综合分析报告」，展示风险简报、结构化会计关注表和 `S01`/`S02` 证据追溯。
4. 最后展示导出文件，说明 Excel 中多个工作表与 Markdown/HTML 一致性。
5. 明确说明：已按轻量化 Prototype 口径完成业务验收，进入 `v1.0.0` 正式发布与功能冻结；不宣称商业级覆盖率、准确率或审计结论。

公开仓库前的检查清单与安全审查见 [`../final-acceptance.md`](../final-acceptance.md)。

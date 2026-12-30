# 案例与来源说明

本页列出手册第十九章使用的公开案例来源，便于读者核对原文和理解数字口径。

## DoorDash：Dasher 支持自动化

- [Path to high-quality LLM-based Dasher support automation — DoorDash Engineering](https://careersatdoordash.com/blog/large-language-modules-based-dasher-support-automation/)
- [A simulation and evaluation flywheel to develop LLM chatbots at scale — DoorDash Engineering](https://careersatdoordash.com/blog/doordash-simulation-evaluation-flywheel-to-develop-llm-chatbots-at-scale/)

第二篇文章描述从历史对话生成测试场景、模拟多轮对话、评估策略遵循情况并驱动迭代的闭环。DoorDash 报告其模拟中的幻觉减少 90%，并称这一结果延续到了生产环境。该数字为 DoorDash 自述，应结合文章中的评测方法与适用范围理解。

## DoorDash：生成式语音自助

- [Building a Generative AI Contact Center Solution for DoorDash — AWS Customer Story](https://aws.amazon.com/solutions/case-studies/doordash-bedrock-case-study/)

AWS 案例称，DoorDash 与 AWS 团队在约两个月内完成可用于真实测试的生成式 AI 语音自助方案；案例还报告每天处理数十万通电话、响应延迟不超过约 2.5 秒、测试能力提升 50 倍和应用开发时间减少 50%。这些均为 AWS 案例发布的指标。

同一页面也提到旧有 Amazon Connect 与 Amazon Lex IVR 的转人工和首次联系解决率结果。它们不能直接归因于后来加入的生成式 AI，因此手册将两代系统的指标分开处理。

## NTT DATA：关键系统事件分析

- [NTT DATA Group cuts incident analysis to 30 minutes with Codex — OpenAI Customer Story](https://openai.com/index/ntt-data/)

OpenAI 客户案例称，一项过去由五名资深工程师耗时三天的复杂事件分析，在 Codex 辅助下于 30 分钟内完成；页面还介绍了 NTT DATA 的 Client Zero 做法、内部 OpenAI Center of Excellence 和安全治理安排。结果来自 OpenAI 发布的客户案例，不是独立审计报告。

## 阅读与引用边界

- 发布方案例提供的是特定组织、时间和工作流下的结果，不能直接预测其他项目收益。
- 不同案例的“完成”“解决”“响应时间”和“成本节省”定义可能不同，比较前应检查口径。
- 将案例经验用于新项目时，应重新建立本地基线、权限边界、评测集和停止条件。

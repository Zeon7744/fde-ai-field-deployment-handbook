# 案例与来源说明

本页列出总纲第十九章的公开案例及系列技术参考，便于读者核对原文、适用条件和数字口径。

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

## Agent、工具调用与风险治理参考

- [Function calling — OpenAI API](https://developers.openai.com/api/docs/guides/function-calling)：用于核对工具调用的接口机制与结构化参数能力。工具调用仍需应用侧权限和业务校验。
- [Using tools — OpenAI API](https://developers.openai.com/api/docs/guides/tools)：用于了解工具集成方式；具体功能应以部署时的官方文档和可用配置为准。
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)：风险识别、治理和持续管理的通用框架。
- [NIST AI RMF Generative AI Profile](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence)：面向生成式 AI 风险管理的补充资料。
- [OWASP GenAI LLM Top 10](https://genai.owasp.org/llm-top-10/)：LLM 与生成式 AI 应用常见安全风险目录，适合作为威胁建模输入。

这些资料提供风险类别和技术参考，具体控制仍需按部署环境、供应商配置和组织政策核验。

## 企业知识与数据集成参考

- [Retrieval — OpenAI API](https://developers.openai.com/api/docs/guides/retrieval)：语义检索、向量存储、过滤和检索结果合成的官方技术说明。手册中的知识治理、权限传播和生产运维建议属于更广泛的工程设计，不能仅靠检索 API 自动实现。
- [Event-driven architecture style — Microsoft Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/event-driven)：事件生产者、通道和消费者等集成架构概念参考。
- [Integration architecture design — Microsoft Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/integration/integration-start-here)：企业系统集成方式与架构选择参考。

## 提示词、审核与多模态参考

- [Prompt engineering — OpenAI API](https://developers.openai.com/api/docs/guides/prompt-engineering)：提示词结构、指令表达与迭代评测的官方指南。提示词仍需结合应用权限、数据边界和本地回归集验证。
- [Images and vision — OpenAI API](https://developers.openai.com/api/docs/guides/images-vision)：图像输入与视觉任务的官方接口说明。
- [Audio and speech — OpenAI API](https://developers.openai.com/api/docs/guides/audio)：语音输入、转写和音频生成相关接口说明。具体能力和约束应按部署时文档核验。
- [Realtime API — OpenAI API](https://developers.openai.com/api/docs/guides/realtime)：实时音频及低延迟交互的接口参考，不替代网络、用户体验和故障回退设计。
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)：用于组织风险治理与持续审查的通用框架，可辅助定义人工监督和上线责任。

## 进阶应用书：容量、语义与本地实验

- [vLLM Metrics](https://docs.vllm.ai/en/latest/usage/metrics/)：推理服务指标参考。指标名与标签随版本变化，部署时应以实际版本和采集端点为准。
- [Google SRE：Handling Overload](https://sre.google/sre-book/handling-overload/)：过载保护、容量和拒绝策略的工程参考。
- [SQLite query_only](https://www.sqlite.org/pragma.html#pragma_query_only)：限制连接数据写入的行为，不等同租户隔离。
- [SQLite Authorizer](https://www.sqlite.org/c3ref/set_authorizer.html)：SQL 准备阶段的授权回调。
- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)：参数绑定、授权回调与进度处理接口。
- [PostgreSQL Row Security Policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)：行级安全策略与特殊角色的适用边界。
- [dbt Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl)：统一指标语义的产品参考，不是本地实验依赖。

两本进阶书的数值来自公式计算、合成数据或固定种子的本地模拟；价格参数完全虚构，没有采用供应商实时报价。M/M/1 的到达与服务假设不等于真实 LLM 调度，KV 公式也不适用于所有模型架构。语义分析实验直接输入受控计划，不证明自然语言解析质量。复现步骤与输出见[实验说明](examples/README.md)。

## 阅读与引用边界

- 发布方案例提供的是特定组织、时间和工作流下的结果，不能直接预测其他项目收益。
- 不同案例的“完成”“解决”“响应时间”和“成本节省”定义可能不同，比较前应检查口径。
- 将案例经验用于新项目时，应重新建立本地基线、权限边界、评测集和停止条件。

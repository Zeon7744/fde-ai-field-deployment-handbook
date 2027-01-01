# 进阶应用书：可复现实验

在仓库根目录运行以下命令。需要 Python 3.10+，使用标准库，无需安装依赖、GPU、模型密钥或访问网络。实验仅使用合成数据和虚构价格，不连接生产系统。

~~~bash
python examples/capacity_lab.py
python examples/semantic_analytics.py
python -m unittest discover -s tests -v
~~~

Windows 若找不到 python，请把命令中的 python 替换为已安装解释器的完整路径；PowerShell 调用带引号的路径时需在前面加 &。

## 容量与成本实验

[capacity_lab.py](capacity_lab.py) 对应[推理服务容量与成本工程](../FDE_AI推理服务容量与成本工程应用书.md)。默认固定随机种子 42，每组采样 200000 个请求并先丢弃 10000 个预热请求。

| 利用率 | 平均响应时间，约秒 | P95，约秒 |
|---|---:|---:|
| 0.40 | 0.840 | 2.508 |
| 0.70 | 1.675 | 4.984 |
| 0.85 | 3.331 | 9.867 |
| 0.95 | 9.934 | 29.134 |

输出还包含每组理论值、KV 示例的 17179869184 字节（16 GiB），以及虚构价格下的一百万次任务费用 9408 计价单位。随机模拟末位可随解释器实现有所变化，理论关系和单位才是解释重点。该模拟没有实现连续批处理、GPU 调度或真实模型，不是 LLM 吞吐基准。

~~~bash
python examples/capacity_lab.py --requests 100000 --seed 42
~~~

## 语义分析实验

[semantic_analytics.py](semantic_analytics.py) 对应[AI 数据分析与语义层应用工程](../FDE_AI数据分析与语义层应用工程书.md)。默认计划查询 A 租户在 2026 年 1 月支付队列中的区域净额，单位是人民币分：

~~~json
{
  "source_rows": 4,
  "truncated": false,
  "rows": [
    {"region": "east", "value": 33000},
    {"region": "west", "value": 10000}
  ]
}
~~~

完整输出还提供指标版本、单位、时间口径与固定教学快照。切换到演示身份 B：

~~~bash
python examples/semantic_analytics.py --principal analyst-b
~~~

结果仅有 east 的 999000 分。身份选项是演示入口，不是生产认证。程序采用受控计划、白名单编译、参数绑定、只读设置和执行预算；没有自然语言模型或数据库行级安全策略。

自定义计划的 JSON 字段、比率查询、被拒绝的输入与生产迁移边界见配套书第十一章。内存数据库在进程退出后丢弃。

## 验证范围

[实验测试](../tests/test_examples.py) 验证理论均值近似、KV 单位、缓存与重试费用、精确金额、租户过滤、日期边界、比率口径、输入拒绝和截断提示。[巡检测试](../tests/test_monitor_feedback.py) 使用本地模拟响应验证分页、失败记录、需求初筛和状态去重，不访问 GitHub。

留言巡检工具需要网络，与本页两个离线实验独立，操作说明见[留言巡检文档](../FEEDBACK_MONITORING.md)。

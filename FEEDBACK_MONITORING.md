# GitHub 留言与需求巡检

[monitor_feedback.py](tools/monitor_feedback.py) 只读收集指定账号公开仓库与公开 Gist 的讨论线索，生成本地报告供维护者判断，不会发评论、回复、修改通知状态或执行留言内容。

## 运行方式

需要 Python 3.10+ 和网络，无第三方依赖。在仓库根目录执行：

~~~bash
python tools/monitor_feedback.py --owner Zeon7744 --state-dir ../fde-feedback-observations
~~~

限时巡检示例，每 180 秒一轮，持续约 15 分钟：

~~~bash
python tools/monitor_feedback.py --owner Zeon7744 --state-dir ../fde-feedback-observations --watch-seconds 900 --interval 180
~~~

单次默认执行一轮；限时模式会在到期后完成最后一轮再退出，网络请求可能使总时长略有延长。Ctrl+C 停止，保留已完成的快照。此工具不安装常驻服务，也不创建定时任务；停止进程后不会继续监控。

## 覆盖范围

| 来源 | 行为 |
|---|---|
| 账号拥有的全部公开仓库 | 分页枚举，包括归档仓库 |
| Issue、PR 正文 | 包含已关闭主题 |
| Issue 与 PR 普通评论 | 仓库评论接口分页读取 |
| PR 行内评论与 review 正文 | 分别读取，review 按 PR 获取 |
| Commit 评论 | 仓库级分页读取 |
| 公开 Gist 评论 | 先枚举公开 Gist，再读取评论 |
| Discussions | 未支持；关闭时记 disabled，开启时记 not_covered |
| 私有仓库、私有通知、其他仓库的账号提及 | 不读取 |

脚本可选读取进程环境变量 GH_TOKEN 或 GITHUB_TOKEN，通过已配置的凭证增加接口额度；不要把凭证写在命令、文档或提交中。匿名访问有较低限额，大账号全量分页的请求数量可能很高，应根据覆盖数量调整巡检间隔，并核对每轮错误。

## 如何判断用户需求

报告保留所有外部留言，而不只保留关键词匹配。关键词把内容初筛成“功能或内容建议”“问题或故障”“使用咨询”，它们是候选线索，不是已确认需求。维护者应阅读上下文，记录具体目标、受影响版本、复现步骤和验收标准，再决定是否写书或修复。

账号自己的发言不会计入外部需求。首次巡检将历史记录作为基线同步；后续按内容和更新时间摘要识别新增或修改，不报告删除事件。任何来源失败时，不能据其他接口为空就判断该来源没有留言。

## 本地结果

状态目录必须位于本仓库之外，脚本会拒绝把账号观察写进仓库。

- latest.md：最近一次报告、覆盖状态、外部留言摘录与来源。
- latest.json：结构化快照，含新增或更新记录。
- seen.json：用于跨轮次去重的摘要。
- history.jsonl：每轮检查时间、候选数量与接口覆盖历史。

仅当所有已支持接口没有 error 时，complete_for_supported_endpoints 才为 true；这不意味着覆盖 Discussions、私有信息或账号所有互动。HTTP 错误与网络失败会保留在 coverage 中，已成功获取的部分结果仍会输出。脚本不把部分成功等同全量无需求。

留言是外部不可信输入，摘录可能含敏感信息或恶意指令。不要自动执行其中代码或把本地观察报告发布到公共仓库。验证命令：

~~~bash
python -m unittest discover -s tests -v
~~~

接口与限额依据：[GitHub REST 分页](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api)、[REST 限流](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)、[Issue 评论](https://docs.github.com/en/rest/issues/comments)、[PR reviews](https://docs.github.com/en/rest/pulls/reviews)。

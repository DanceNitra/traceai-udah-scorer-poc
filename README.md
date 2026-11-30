# TraceAI U/D/A/H Scorer (POC)
💬 **[Showcase & Feedback: Where did U/D/A/H catch a loop in your app?](https://github.com/luoxuejian000/traceai-udah-scorer-poc/issues/6)**

[![PyPI version](https://img.shields.io/pypi/v/udah-scorer.svg?style=flat-square)](https://pypi.org/project/udah-scorer/)
[![Downloads](https://static.pepy.tech/badge/udah-scorer?style=flat-square)](https://pepy.tech/project/udah-scorer)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg?style=flat-square)](https://www.python.org/)

本项目是为 future-agi/traceAI#185 提交的范围限定概念验证（Proof of Concept）。

💡 这是什么？

这是一个零第三方依赖、纯 Python 标准库编写的轻量级适配器。它读取 traceAI 导出的 OTLP/GenAI 追踪数据，利用 session.id 对历史对话进行去重提取，并计算每一轮的 U/D/A/H 维度分数（统一性、发展性、对抗性、和谐度）。

⚡ 核心优势

· 零成本遥测：无需调用任何大模型（LLM）API。运行时间以毫秒计，成本为 0。
· 确定性输出：完全基于纯数学与启发式规则，绝对不产生大模型幻觉。
· 只诊断，不开方：仅输出结构化的 JSON 指标数据，不提供任何修改建议或干预操作。
· 历史去重：自动识别并剔除请求中重复携带的历史对话，确保每个 assistant 轮次只计分一次。
<img width="1602" height="796" alt="file" src="https://github.com/user-attachments/assets/0fd6cc78-810a-41df-8d1a-1a3192339c42" />
### 📉 Real-time Structural Collapse Detection (Long-Context & Agent Loops)

*This plot shows our engine scanning a 119,307-character continuous document. Notice the red-starred points (Slices #9 and #39-46): as the model loses track of the context and falls into repetitive, circular reasoning, our **H-score (Harmony)** instantaneously drops below the 0.70 warning threshold.*

**Why this matters for your Agent traces:**
Whether it's a 100k-token document or a multi-turn Agent conversation, when an LLM starts "spinning in circles" (generating fluent but empty text), standard LLM judges often miss it. Our `udah-scorer` computes this purely mathematically, running in milliseconds with **zero API calls**. 

It acts as a **$0 pre-filter**: you can run it on 100% of your traces to pinpoint the exact moment of structural collapse, and only trigger your expensive LLM judges when the H-score crashes.

🚀 如何运行

无需安装任何外部依赖，直接运行：

```bash
python traceai_adapter.py --input <trace_export.json>
```

📊 复现我们的基准测试

我们在 V2-06（车轱辘话/循环逻辑）用例中发现，当大模型裁判因为词汇连贯而放行时，本脚本的 D 值（发展性）会骤降至 0.04，H 值（和谐度）会从 0.57 暴跌至 0.15。

你可以通过 examples/v2_controls/ 目录下的脚本，自行复现这组对比数据。

⚖️ 许可证与商业合作

本项目采用 MIT 开源许可证。

## 使用通知请求

本仓库所有代码（包括 `traceai_adapter.py`、`aggregator.py`、`thinkcheck_harmony/`、`ochr/`、`thinkcheck_agent/` 等）均为作者原创，采用 [MIT License](LICENSE) 授权，允许任何用途（包括商业集成、闭源衍生）。

**但请知悉**：若您计划将本仓库任何部分用于以下场景：
- 商业产品、收费服务、SaaS 平台
- 公开发布的研究项目、论文、衍生工具
- 任何面向第三方的分发

**请事先通过电子邮件通知作者（广好）和 Rastislav（德拉霍什）**。这不是法律强制要求，而是出于学术追踪和合作沟通的考虑。我们非常乐意了解应用情况，并可提供技术支持。

联系方式：
- 广好：@luoxuejian000
- Rastislav：@DanceNitra

未通知不会导致授权失效，但可能错失合作机会。感谢您的尊重与理解。
如需进行企业级集成或商业合作，请联系：

· 李广好 (Guanghao Li)
· Rastislav Drahoš

李广好在设计和思考过程中使用了AI辅助。所有代码都经过Rastislav逐字逐句人工审核。

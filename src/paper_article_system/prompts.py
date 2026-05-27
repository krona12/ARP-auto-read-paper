from __future__ import annotations

import json
from textwrap import dedent
from typing import Any

from .models import FigureCandidate, PaperRecord


STYLE_REFERENCE = """
目标文章风格：
- 开头用一个真实研究痛点切入，不直接堆摘要。
- 先给“论文信息”小节：标题、来源、日期、代码/项目、任务领域。
- 主体固定回答：解决什么问题、核心方法怎么做、实验是否站得住、局限性、结论启发。
- 语言是中文科普型技术解读：句子短，有判断，有解释；不要营销腔。
- 每个强结论后面必须给论文证据：公式、模块、表格指标、消融或实验设置。
- 对不确定的信息明确写“论文正文未展开”或“需要结合 supplementary/code 核验”。
- 实验部分必须优先检查 Table I/II/III 等主结果表，不要因为表格抽取混乱就轻易说“主结果缺失”。
- 图片只用短中文图注，不要直接复读英文 caption。插图格式优先用 {{FIGURE:path|中文短图注}}。
- 发布稿中禁止出现“给定文本中”“材料截断”“我没有看到”等内部审阅痕迹。
"""


LENGTH_PROFILES: dict[str, dict[str, Any]] = {
    "short": {
        "label": "短篇速读",
        "target_cn_chars": 1900,
        "min_cn_chars": 1500,
        "max_cn_chars": 2300,
        "section_plan": "4-5 个二级标题；方法只拆 2-3 个关键模块；实验只保留主结果和 1 个消融/部署证据。",
        "figure_plan": "建议 3-4 张图：首图、方法图、主结果图，必要时补一张案例图。",
        "detail_policy": "删掉支线背景、长公式推导、过细 appendix 信息；优先让读者快速复述论文主线。",
    },
    "standard": {
        "label": "标准公众号解读",
        "target_cn_chars": 3000,
        "min_cn_chars": 2600,
        "max_cn_chars": 3600,
        "section_plan": "5-7 个二级标题；方法拆 3-4 个真实运行模块；实验写主结果、关键消融、效率或真实部署。",
        "figure_plan": "建议 4-6 张图：首图、整体框架、关键模块/数据流程、主实验或案例。",
        "detail_policy": "这是默认档位，严格贴近样例公众号文章体量：信息密度高，但不写成论文复述。",
    },
    "long": {
        "label": "长篇深读",
        "target_cn_chars": 4800,
        "min_cn_chars": 4000,
        "max_cn_chars": 6000,
        "section_plan": "7-9 个二级标题；方法、数据、实验各自展开；保留关键公式、训练细节和多组消融。",
        "figure_plan": "建议 5-8 张图：框架、模块、数据、主结果、消融、真实案例按需选择。",
        "detail_policy": "适合重方法或重系统论文；允许更多表格重排，但每个表格必须服务一个明确判断。",
    },
    "deep": {
        "label": "深度专题",
        "target_cn_chars": 7500,
        "min_cn_chars": 6500,
        "max_cn_chars": 9000,
        "section_plan": "8-12 个二级标题；像专题文章一样完整展开背景、方法、公式、实验、局限和领域影响。",
        "figure_plan": "建议 6-10 张图；需要覆盖方法链路、数据构造、实验对比和失败案例。",
        "detail_policy": "适合做系列长文或知识库文章；可以加入更多上下文，但不能引入论文外事实作为结论依据。",
    },
}


def resolve_article_length(article_config: dict[str, Any], max_figures: int) -> dict[str, Any]:
    profile_name = str(article_config.get("length_profile") or "standard").strip().lower()
    base = dict(LENGTH_PROFILES.get(profile_name) or LENGTH_PROFILES["standard"])
    base["name"] = profile_name if profile_name in LENGTH_PROFILES else "standard"

    profile_overrides = article_config.get("length_profiles", {}).get(base["name"], {})
    if isinstance(profile_overrides, dict):
        base.update({key: value for key, value in profile_overrides.items() if value not in (None, "")})

    for key in ("target_cn_chars", "min_cn_chars", "max_cn_chars"):
        value = article_config.get(key)
        if value not in (None, ""):
            base[key] = int(value)
    base["max_figures_allowed"] = int(max_figures)
    return base


def _format_length_guide(length_profile: dict[str, Any] | None, max_figures: int) -> str:
    profile = length_profile or resolve_article_length({}, max_figures)
    return dedent(
        f"""
        篇幅档位：{profile.get("name", "standard")}（{profile.get("label", "标准公众号解读")}）
        - 目标正文长度：约 {profile.get("target_cn_chars")} 个中文字符。
        - 可接受范围：{profile.get("min_cn_chars")} - {profile.get("max_cn_chars")} 个中文字符，不含 frontmatter、链接、代码块和图片 URL。
        - 章节密度：{profile.get("section_plan")}
        - 图片密度：{profile.get("figure_plan")} 本次最多允许插入 {profile.get("max_figures_allowed", max_figures)} 张图。
        - 取舍策略：{profile.get("detail_policy")}
        - 如果材料很多，优先保留 motivation、核心创新、method 运行链路、主实验数字、关键消融、局限；压缩铺垫和重复解释。
        - 如果材料不足，不要灌水扩写；把缺失处写成可核验的谨慎表述。
        """
    ).strip()


def _paper_json(paper: PaperRecord) -> str:
    return json.dumps(paper.to_dict(), ensure_ascii=False, indent=2)


def _figure_manifest(figures: list[FigureCandidate]) -> str:
    return json.dumps([item.to_dict() for item in figures], ensure_ascii=False, indent=2)


def build_analysis_prompt(
    paper: PaperRecord,
    section_pack: dict[str, str],
    figures: list[FigureCandidate],
    style_reference: str = "",
) -> str:
    section_text = json.dumps(section_pack, ensure_ascii=False, indent=2)
    return dedent(
        f"""
        你是一个严谨的科研论文阅读员，任务是把论文读成后续可写公众号文章的结构化材料。

        请遵守：
        1. 只基于我给你的论文文本和图片 caption，不要编造论文没有出现的结果。
        2. 如果 PDF 抽取导致文字混乱，请根据上下文谨慎判断，并标注不确定。
        3. 输出必须是严格 JSON，不要包 Markdown 代码块。
        4. 中文输出，但保留必要英文术语和方法名。
        5. 阅读时要主动寻找 motivation、gap、contribution、method、experiment、limitation 和关键图。
        6. 实验部分优先检查主结果表、消融表、效率表和真实部署结果；每个数字都要能回到论文证据。

        {STYLE_REFERENCE}

        本次采用的公众号风格规则：
        {style_reference}

        论文元信息：
        {_paper_json(paper)}

        候选图片：
        {_figure_manifest(figures)}

        论文分段文本：
        {section_text}

        请输出 JSON，字段如下：
        {{
          "one_sentence": "一句话讲清论文做了什么",
          "reader_hook": "适合文章开头的真实痛点/类比",
          "problem": {{
            "background": [],
            "core_gap": [],
            "why_it_matters": []
          }},
          "motivation": [],
          "novelty": [],
          "contributions": [],
          "method": {{
            "high_level_pipeline": [],
            "modules": [
              {{
                "name": "",
                "role": "",
                "how_it_works": "",
                "evidence_from_paper": ""
              }}
            ],
            "key_equations_or_algorithms": []
          }},
          "experiments": {{
            "datasets": [],
            "baselines": [],
            "main_benchmark_tables": [],
            "main_results": [],
            "ablations": [],
            "efficiency_or_cost": [],
            "evidence_strength": ""
          }},
          "limitations": [],
          "best_figures": [
            {{
              "path": "",
              "why_use": "",
              "where_to_place": "problem|method|experiment|conclusion"
            }}
          ],
          "article_outline": [
            {{"heading": "", "key_points": []}}
          ],
          "uncertain_points": []
        }}
        """
    ).strip()


def build_article_prompt(
    paper: PaperRecord,
    analysis_json_or_text: str,
    figures: list[FigureCandidate],
    max_figures: int,
    style_reference: str = "",
    length_profile: dict[str, Any] | None = None,
) -> str:
    figures_payload = _figure_manifest(figures[:max_figures])
    length_guide = _format_length_guide(length_profile, max_figures)
    return dedent(
        f"""
        你是中文科研公众号作者。请把下面的论文阅读材料写成一篇完整 Markdown 文章。

        写作硬要求：
        - 不要写成论文摘要，要写成“读完之后读者真正知道这篇论文为什么重要”的解读文。
        - 结构参考：开头痛点 -> 论文信息 -> 1 解决什么问题 -> 2 方法怎么做 -> 3 实验结果 -> 4 局限性 -> 结论。
        - 保留关键公式、模块名、指标数字、表格结论。
        - 不要编造数据；不确定处写清楚。
        - 在合适位置插入图片占位符，格式必须使用：{{{{FIGURE:path}}}}，path 来自候选图片。
        - 更推荐插入带中文短图注的占位符：{{{{FIGURE:path|一句中文短图注}}}}。
        - 不要把英文 caption 原样写到正文里，也不要重复长图注。
        - 最多插入 {max_figures} 张图。
        - 如果候选图看起来像整页截图、包含论文标题作者、混入无关正文/table，或主体疑似被截断，不要把它当作最终配图；应在图片质量检查后重裁。
        - 输出纯 Markdown，不要解释你怎么写。

        {STYLE_REFERENCE}

        篇幅控制（必须执行）：
        {length_guide}

        去 AI 味硬规则（必须执行）：
        - 不要写“本文将介绍”“随着人工智能的发展”“给定文本中”“材料显示”“从提供的信息来看”等模板句或内部处理痕迹。
        - 不要每节都写成“定义 -> 解释 -> 小结”的同一节奏；段落长短要有变化，允许短句停顿。
        - 不要滥用“重要、显著、全面、强大、复杂、深度”等空泛形容词；每个强判断后面必须有论文证据。
        - 不要用夸张营销词替代事实；SOTA、零样本、真实部署、鲁棒性等表述必须绑定 benchmark、指标、设置或图表。
        - 少用“首先/其次/最后/此外/总而言之”，只有真实逻辑推进需要时才用。
        - 禁用反差模板句：不要写“最麻烦的地方往往”“真正困难的是”“这篇论文的判断很直接”“这件事的价值不在于”“重点不是”“意义不只是”。
        - 禁用独立成段的“不是 X。也不是 Y。而是 Z。”；慎用“不是 X，而是 Y”“不只是 X，而是 Y”“X 不是 A，而是 B”。需要对比时，写成技术路线、输入假设、模块或实验设置的具体差异。
        - 禁用裸评价词和口播腔：不要写“很直接”“很关键”“很清楚”“很有意思”“很实际”“值得看”“容易被忽略”“这里暴露的是”“背后原因是”。
        - 禁用口播总结链：不要写“换句话说”“更准确地说”“也就是说”“不是终点”“更像一个信号”。用“该消融支持”“该结果表明”“该限制来自”直接连接证据和推论。
        - 禁用口语动词替代技术描述：不要写“捞出来”“拎出来”“吃 token”“崩掉”“跑得动”；改为“抽取”“单独分析”“token 预算”“性能下降”“部署可行性”。
        - 标题和段落要像作者在做取舍：可以有判断，但不能有口号；可以有类比，但类比之后必须回到技术机制。
        - 结尾要回到论文的真实贡献、代价和启发，不要写鸡汤式升华或行动号召。

        本次采用的公众号风格规则：
        {style_reference}

        论文元信息：
        {_paper_json(paper)}

        候选图片：
        {figures_payload}

        结构化阅读材料：
        {analysis_json_or_text}
        """
    ).strip()

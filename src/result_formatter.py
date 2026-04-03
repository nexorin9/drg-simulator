"""分组结果输出格式化器

将 DRG 分组结果格式化为可读输出（JSON、控制台表格、Markdown）。
"""

import json
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .engine import GroupResult


class ResultFormatter:
    """分组结果格式化器

    支持 JSON、控制台表格、Markdown 三种输出格式。
    """

    def __init__(self, result: GroupResult):
        """初始化格式化器

        Args:
            result: 分组结果
        """
        self.result = result

    def to_dict(self) -> dict:
        """转换为字典格式

        Returns:
            分组结果的字典表示
        """
        if self.result.success:
            return {
                "success": True,
                "grouping": {
                    "mdc": {
                        "code": self.result.mdc_code,
                        "name": self.result.mdc_name,
                    },
                    "adrg": {
                        "code": self.result.adrg_code,
                        "name": self.result.adrg_name,
                    },
                    "drg": {
                        "code": self.result.drg_code,
                        "name": self.result.drg_name,
                    },
                },
                "billing": {
                    "weight": self.result.weight,
                    "rate": self.result.rate,
                    "estimated_income": self.result.estimated_income,
                },
                "tier": self.result.tier,
                "matched_by": self.result.matched_by,
                "cc_mcc_detail": (
                    [j.to_dict() for j in self.result.cc_mcc_detail]
                    if self.result.cc_mcc_detail
                    else []
                ),
            }
        else:
            return {
                "success": False,
                "error": self.result.error_message,
            }

    def to_json(self, indent: Optional[int] = 2) -> str:
        """格式化为 JSON 字符串

        Args:
            indent: JSON 缩进空格数，None 则不缩进

        Returns:
            JSON 格式字符串
        """
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_console_table(self, console: Optional[Console] = None) -> None:
        """输出到控制台表格

        使用 rich 库在终端渲染美观的表格。

        Args:
            console: Rich Console 实例，默认创建新实例
        """
        if console is None:
            console = Console()

        if not self.result.success:
            console.print(
                Panel(
                    f"[bold red]分组失败[/bold red]\n{self.result.error_message}",
                    title="DRG 分组结果",
                    border_style="red",
                )
            )
            return

        # 主信息面板
        main_info = Text()
        main_info.append("主诊断分类\n", style="bold cyan")
        main_info.append(f"  MDC: {self.result.mdc_code} - {self.result.mdc_name}\n")
        main_info.append(f"  ADRG: {self.result.adrg_code} - {self.result.adrg_name}\n")
        main_info.append(f"  DRG: {self.result.drg_code} - {self.result.drg_name}\n")

        tier_styles = {"A": "red", "B": "yellow", "C": "green"}
        tier_names = {"A": "严重并发症", "B": "并发症", "C": "无并发症"}
        tier_style = tier_styles.get(self.result.tier, "white")
        tier_name = tier_names.get(self.result.tier, "")

        main_info.append(f"\n分组层级: ", style="bold cyan")
        main_info.append(f"[{tier_style}]{self.result.tier}({tier_name})[/{tier_style}]\n")

        match_methods = {"diagnosis": "主诊断匹配", "procedure": "手术操作匹配"}
        main_info.append(
            f"匹配方式: {match_methods.get(self.result.matched_by, self.result.matched_by)}\n"
        )

        console.print(Panel(main_info, title="DRG 分组结果", border_style="cyan"))

        # 费用信息表格
        billing_table = Table(title="费用信息", show_header=True, header_style="bold magenta")
        billing_table.add_column("项目", style="cyan", width=15)
        billing_table.add_column("数值", style="green", width=20)

        billing_table.add_row("DRG 权重", f"{self.result.weight:.2f}")
        billing_table.add_row("费率 (元)", f"{self.result.rate:,.2f}")
        billing_table.add_row("预估收入 (元)", f"{self.result.estimated_income:,.2f}")

        console.print(billing_table)

        # CC/MCC 详细信息
        if self.result.cc_mcc_detail:
            cc_table = Table(
                title="次诊断 CC/MCC 判定",
                show_header=True,
                header_style="bold yellow",
            )
            cc_table.add_column("诊断编码", style="cyan", width=12)
            cc_table.add_column("诊断名称", style="white", width=25)
            cc_table.add_column("判定", style="bold", width=10)
            cc_table.add_column("匹配 DRG", style="dim", width=10)

            for judgment in self.result.cc_mcc_detail:
                judgment_style = "red" if judgment.judgment == "MCC" else (
                    "yellow" if judgment.judgment == "CC" else "dim"
                )
                judgment_text = judgment.judgment if judgment.judgment != "None" else "-"
                cc_table.add_row(
                    judgment.code,
                    judgment.name,
                    f"[{judgment_style}]{judgment_text}[/{judgment_style}]",
                    judgment.matched_drg or "-",
                )

            console.print(cc_table)

            # CC/MCC 统计
            mcc_count = sum(1 for j in self.result.cc_mcc_detail if j.judgment == "MCC")
            cc_count = sum(1 for j in self.result.cc_mcc_detail if j.judgment == "CC")
            none_count = sum(1 for j in self.result.cc_mcc_detail if j.judgment == "None")

            stats = Text()
            stats.append(f"MCC: {mcc_count} | ", style="red bold")
            stats.append(f"CC: {cc_count} | ", style="yellow bold")
            stats.append(f"无并发症: {none_count}", style="dim")
            console.print(stats)

    def to_markdown(self) -> str:
        """格式化为 Markdown 表格

        用于对比报告的 Markdown 输出。

        Returns:
            Markdown 格式字符串
        """
        if not self.result.success:
            return f"## 分组失败\n\n**错误信息**: {self.result.error_message}\n"

        tier_names = {"A": "严重并发症", "B": "并发症", "C": "无并发症"}

        md = []
        md.append("## DRG 分组结果\n")

        # 基本信息
        md.append("### 基本信息\n")
        md.append("| 项目 | 值 |")
        md.append("| --- | --- |")
        md.append(f"| MDC | {self.result.mdc_code} - {self.result.mdc_name} |")
        md.append(f"| ADRG | {self.result.adrg_code} - {self.result.adrg_name} |")
        md.append(f"| DRG | {self.result.drg_code} - {self.result.drg_name} |")
        md.append(f"| 分组层级 | {self.result.tier}({tier_names.get(self.result.tier, '')}) |")
        md.append(f"| 匹配方式 | {'手术操作匹配' if self.result.matched_by == 'procedure' else '主诊断匹配'} |")
        md.append("")  # 空行

        # 费用信息
        md.append("### 费用信息\n")
        md.append("| 项目 | 数值 |")
        md.append("| --- | --- |")
        md.append(f"| DRG 权重 | {self.result.weight:.2f} |")
        md.append(f"| 费率 (元) | {self.result.rate:,.2f} |")
        md.append(f"| 预估收入 (元) | {self.result.estimated_income:,.2f} |")
        md.append("")  # 空行

        # CC/MCC 详情
        if self.result.cc_mcc_detail:
            md.append("### 次诊断 CC/MCC 判定\n")
            md.append("| 诊断编码 | 诊断名称 | 判定 | 匹配 DRG |")
            md.append("| --- | --- | --- | --- |")
            for judgment in self.result.cc_mcc_detail:
                judgment_text = judgment.judgment if judgment.judgment != "None" else "-"
                md.append(
                    f"| {judgment.code} | {judgment.name} | {judgment_text} | {judgment.matched_drg or '-'} |"
                )
            md.append("")  # 空行

            # 统计
            mcc_count = sum(1 for j in self.result.cc_mcc_detail if j.judgment == "MCC")
            cc_count = sum(1 for j in self.result.cc_mcc_detail if j.judgment == "CC")
            none_count = sum(1 for j in self.result.cc_mcc_detail if j.judgment == "None")

            md.append(f"**统计**: MCC {mcc_count} 个 | CC {cc_count} 个 | 无并发症 {none_count} 个\n")

        return "\n".join(md)


def format_result(result: GroupResult, format_type: str = "console") -> str:
    """便捷格式化函数

    Args:
        result: 分组结果
        format_type: 输出格式 - "json", "console", "markdown"

    Returns:
        格式化后的字符串（console 格式返回空字符串，直接输出到控制台）
    """
    formatter = ResultFormatter(result)

    if format_type == "json":
        return formatter.to_json()
    elif format_type == "markdown":
        return formatter.to_markdown()
    else:  # console
        formatter.to_console_table()
        return ""


def format_multiple_results(
    results: list[GroupResult],
    format_type: str = "console",
) -> str:
    """格式化多个分组结果

    Args:
        results: 分组结果列表
        format_type: 输出格式 - "json", "console", "markdown"

    Returns:
        格式化后的字符串
    """
    if format_type == "json":
        formatter = ResultFormatter(results[0]) if results else None
        if formatter is None:
            return json.dumps([], indent=2, ensure_ascii=False)
        return json.dumps(
            [ResultFormatter(r).to_dict() for r in results],
            indent=2,
            ensure_ascii=False,
        )
    elif format_type == "markdown":
        md_lines = ["# DRG 分组对比报告\n"]
        for i, result in enumerate(results, 1):
            md_lines.append(f"## 组合 {i}\n")
            md_lines.append(ResultFormatter(result).to_markdown())
            md_lines.append("\n---\n")
        return "\n".join(md_lines)
    else:  # console
        console = Console()
        for i, result in enumerate(results, 1):
            console.print(f"\n[bold cyan]===== 组合 {i} =====[/bold cyan]")
            ResultFormatter(result).to_console_table(console)
        return ""

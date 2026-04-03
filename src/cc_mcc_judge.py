"""次诊断 CC/MCC 判断模块

判断次诊断是否为 CC（Complication/Comorbidity）或 MCC（Major CC），
影响最终 DRG 分组层级。
"""

import os
from pathlib import Path
from typing import Optional

from .rules_loader import RuleLoader


class DiagnosisJudgment:
    """单条次诊断的判断结果"""

    def __init__(self, code: str, name: str, judgment: str, matched_drg: Optional[str] = None):
        """初始化判断结果

        Args:
            code: 诊断编码
            name: 诊断名称
            judgment: 判断结果 - "MCC", "CC", 或 "None"
            matched_drg: 匹配到的 DRG 编码（如果有）
        """
        self.code = code
        self.name = name
        self.judgment = judgment  # "MCC", "CC", "None"
        self.matched_drg = matched_drg

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "code": self.code,
            "name": self.name,
            "judgment": self.judgment,
            "matched_drg": self.matched_drg,
        }

    def __repr__(self) -> str:
        return f"DiagnosisJudgment({self.code}, {self.name}, {self.judgment})"


class CC_MCC_Judge:
    """CC/MCC 判断器

    根据次诊断列表，判断每个诊断是否为 CC 或 MCC，
    并确定分组层级。
    """

    def __init__(self, rule_loader: Optional[RuleLoader] = None):
        """初始化判断器

        Args:
            rule_loader: 规则加载器实例，如果为 None 则创建新实例
        """
        if rule_loader is None:
            self.rule_loader = RuleLoader()
        else:
            self.rule_loader = rule_loader

        # 构建 CC/MCC 索引
        # mcc_index: 诊断编码 -> DRG编码列表（该诊断作为 MCC 出现）
        # cc_index: 诊断编码 -> DRG编码列表（该诊断作为 CC 出现）
        self._mcc_index: dict[str, list[str]] = {}
        self._cc_index: dict[str, list[str]] = {}
        self._indexed = False

    def _build_index(self) -> None:
        """构建 CC/MCC 索引"""
        if self._indexed:
            return

        self.rule_loader.load_cc_mcc_data()
        drgs = self.rule_loader.get_all_drgs()

        for drg in drgs:
            drg_code = drg.get("code")

            # 索引 MCC
            for mcc in drg.get("mcc_list", []):
                mcc_code = mcc.get("code")
                if mcc_code not in self._mcc_index:
                    self._mcc_index[mcc_code] = []
                self._mcc_index[mcc_code].append(drg_code)

            # 索引 CC（MCC 列表中的诊断也可能出现在 CC 列表中作为次级）
            for cc in drg.get("cc_list", []):
                cc_code = cc.get("code")
                if cc_code not in self._cc_index:
                    self._cc_index[cc_code] = []
                self._cc_index[cc_code].append(drg_code)

        self._indexed = True

    def load_cc_mcc_lists(self) -> None:
        """加载 CC/MCC 列表（兼容旧接口）"""
        self._build_index()

    def _normalize_code(self, code: str) -> str:
        """规范化诊断编码

        去除空白，统一大小写。

        Args:
            code: 原始编码

        Returns:
            规范化后的编码
        """
        return code.strip().upper()

    def _match_diagnosis(self, code: str, target_adrg: Optional[str] = None) -> tuple[str, Optional[str]]:
        """匹配诊断

        在 CC/MCC 索引中查找诊断编码。

        Args:
            code: 诊断编码
            target_adrg: 目标 ADRG 编码，限定检查范围

        Returns:
            (判断结果, 匹配的DRG编码)，判断结果为 "MCC", "CC", 或 "None"
        """
        self._build_index()

        normalized = self._normalize_code(code)

        # 如果指定了 target_adrg，获取该 ADRG 下的所有 DRG
        target_drgs = None
        if target_adrg:
            target_drgs = self.rule_loader.get_drgs_for_adrg(target_adrg)
            target_drg_codes = set(drg.get("code") for drg in target_drgs) if target_drgs else None
        else:
            target_drg_codes = None

        def is_in_target(drg_codes: list[str]) -> bool:
            """检查 DRG 是否在目标范围内"""
            if target_drg_codes is None:
                return True
            return any(drg in target_drg_codes for drg in drg_codes)

        # 首先检查是否在 MCC 列表中
        if normalized in self._mcc_index:
            matched_drgs = self._mcc_index[normalized]
            if is_in_target(matched_drgs):
                return ("MCC", matched_drgs[0])

        # 然后检查是否在 CC 列表中
        if normalized in self._cc_index:
            matched_drgs = self._cc_index[normalized]
            if is_in_target(matched_drgs):
                return ("CC", matched_drgs[0])

        # 前缀匹配：检查是否有以该编码开头的 MCC
        for mcc_code in self._mcc_index:
            if mcc_code.startswith(normalized) or normalized.startswith(mcc_code):
                matched_drgs = self._mcc_index[mcc_code]
                if is_in_target(matched_drgs):
                    return ("MCC", matched_drgs[0])

        # 前缀匹配：检查是否有以该编码开头的 CC
        for cc_code in self._cc_index:
            if cc_code.startswith(normalized) or normalized.startswith(cc_code):
                matched_drgs = self._cc_index[cc_code]
                if is_in_target(matched_drgs):
                    return ("CC", matched_drgs[0])

        return ("None", None)

    def judge(self, secondary_diagnoses: list[dict], target_adrg: Optional[str] = None) -> list[DiagnosisJudgment]:
        """判断次诊断列表中的每个诊断

        Args:
            secondary_diagnoses: 次诊断列表，每个元素为 {code: str, name: str}
            target_adrg: 目标 ADRG 编码，用于限定 CC/MCC 检查范围

        Returns:
            判断结果列表
        """
        self._build_index()

        results = []
        for diagnosis in secondary_diagnoses:
            code = diagnosis.get("code", "")
            name = diagnosis.get("name", "未知诊断")

            if not code:
                results.append(DiagnosisJudgment(code, name, "None"))
                continue

            judgment, matched_drg = self._match_diagnosis(code, target_adrg)
            results.append(DiagnosisJudgment(code, name, judgment, matched_drg))

        return results

    def judge_by_codes(self, codes: list[str], target_adrg: Optional[str] = None) -> list[DiagnosisJudgment]:
        """根据诊断编码列表判断（无名称时使用编码作为名称）

        Args:
            codes: 诊断编码列表
            target_adrg: 目标 ADRG 编码

        Returns:
            判断结果列表
        """
        diagnoses = [{"code": code, "name": code} for code in codes]
        return self.judge(diagnoses, target_adrg)

    def get_cc_count(self, judgments: list[DiagnosisJudgment]) -> int:
        """获取 CC 数量（不包括 MCC）

        Args:
            judgments: 判断结果列表

        Returns:
            CC 数量（MCC 不计入）
        """
        return sum(1 for j in judgments if j.judgment == "CC")

    def get_mcc_count(self, judgments: list[DiagnosisJudgment]) -> int:
        """获取 MCC 数量

        Args:
            judgments: 判断结果列表

        Returns:
            MCC 数量
        """
        return sum(1 for j in judgments if j.judgment == "MCC")

    def get_complication_count(self, judgments: list[DiagnosisJudgment]) -> int:
        """获取并发症总数（CC + MCC）

        Args:
            judgments: 判断结果列表

        Returns:
            并发症总数
        """
        return sum(1 for j in judgments if j.judgment in ("CC", "MCC"))

    def determine_tier(self, judgments: list[DiagnosisJudgment]) -> str:
        """根据 CC/MCC 数量确定分组层级

        分层规则：
        - 有 MCC → A 层（严重并发症）
        - 有 CC（无 MCC）→ B 层（中等并发症）
        - 无 CC/MCC → C 层（无并发症）

        Args:
            judgments: 判断结果列表

        Returns:
            层级标识："A"（伴严重并发症）、"B"（伴并发症）、"C"（不伴并发症）
        """
        mcc_count = self.get_mcc_count(judgments)
        cc_count = self.get_cc_count(judgments)

        if mcc_count > 0:
            return "A"  # 伴严重并发症
        elif cc_count > 0:
            return "B"  # 伴并发症
        else:
            return "C"  # 不伴并发症

    def get_judgment_summary(self, judgments: list[DiagnosisJudgment]) -> dict:
        """获取判断结果摘要

        Args:
            judgments: 判断结果列表

        Returns:
            包含统计信息的字典
        """
        mcc_count = self.get_mcc_count(judgments)
        cc_count = self.get_cc_count(judgments)
        none_count = sum(1 for j in judgments if j.judgment == "None")

        return {
            "total": len(judgments),
            "mcc_count": mcc_count,
            "cc_count": cc_count,
            "none_count": none_count,
            "tier": self.determine_tier(judgments),
            "details": [j.to_dict() for j in judgments],
        }

    def get_all_mcc_codes(self) -> list[str]:
        """获取所有 MCC 诊断编码

        Returns:
            MCC 编码列表
        """
        self._build_index()
        return list(self._mcc_index.keys())

    def get_all_cc_codes(self) -> list[str]:
        """获取所有 CC 诊断编码

        Returns:
            CC 编码列表
        """
        self._build_index()
        return list(self._cc_index.keys())

    def is_mcc(self, code: str) -> bool:
        """判断编码是否为 MCC

        Args:
            code: 诊断编码

        Returns:
            是否为 MCC
        """
        self._build_index()
        normalized = self._normalize_code(code)
        return normalized in self._mcc_index

    def is_cc(self, code: str) -> bool:
        """判断编码是否为 CC

        Args:
            code: 诊断编码

        Returns:
            是否为 CC（不含 MCC）
        """
        self._build_index()
        normalized = self._normalize_code(code)
        return normalized in self._cc_index and normalized not in self._mcc_index

    def is_complication(self, code: str) -> bool:
        """判断编码是否为并发症（CC 或 MCC）

        Args:
            code: 诊断编码

        Returns:
            是否为 CC 或 MCC
        """
        self._build_index()
        normalized = self._normalize_code(code)
        return normalized in self._mcc_index or normalized in self._cc_index

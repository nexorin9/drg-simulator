"""核心 DRG 分组引擎

整合主诊断、手术操作、次诊断信息，执行完整 DRG 分组流程。
"""

from typing import Optional

from .rules_loader import RuleLoader
from .diagnosis_matcher import DiagnosisMatcher
from .procedure_matcher import ProcedureMatcher
from .cc_mcc_judge import CC_MCC_Judge, DiagnosisJudgment


class GroupResult:
    """单次分组结果"""

    def __init__(
        self,
        success: bool,
        mdc_code: Optional[str] = None,
        mdc_name: Optional[str] = None,
        adrg_code: Optional[str] = None,
        adrg_name: Optional[str] = None,
        drg_code: Optional[str] = None,
        drg_name: Optional[str] = None,
        weight: Optional[float] = None,
        rate: Optional[float] = None,
        estimated_income: Optional[float] = None,
        tier: Optional[str] = None,
        cc_mcc_detail: Optional[list[DiagnosisJudgment]] = None,
        error_message: Optional[str] = None,
        matched_by: Optional[str] = None,  # "diagnosis" or "procedure"
    ):
        self.success = success
        self.mdc_code = mdc_code
        self.mdc_name = mdc_name
        self.adrg_code = adrg_code
        self.adrg_name = adrg_name
        self.drg_code = drg_code
        self.drg_name = drg_name
        self.weight = weight
        self.rate = rate
        self.estimated_income = estimated_income
        self.tier = tier
        self.cc_mcc_detail = cc_mcc_detail or []
        self.error_message = error_message
        self.matched_by = matched_by

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "success": self.success,
            "mdc_code": self.mdc_code,
            "mdc_name": self.mdc_name,
            "adrg_code": self.adrg_code,
            "adrg_name": self.adrg_name,
            "drg_code": self.drg_code,
            "drg_name": self.drg_name,
            "weight": self.weight,
            "rate": self.rate,
            "estimated_income": self.estimated_income,
            "tier": self.tier,
            "matched_by": self.matched_by,
            "cc_mcc_detail": (
                [j.to_dict() for j in self.cc_mcc_detail] if self.cc_mcc_detail else []
            ),
            "error_message": self.error_message,
        }


class DRGEngine:
    """DRG 分组引擎

    整合主诊断、手术操作、次诊断信息，执行完整 DRG 分组流程。

    分组流程：
    1. 主诊断匹配 → MDC + ADRG
    2. 若有手术操作 → 尝试手术匹配 ADRG（可能覆盖诊断匹配）
    3. 获取 ADRG 下的所有 DRG
    4. 判断次诊断的 CC/MCC 状态
    5. 根据 CC/MCC 确定层级（A/B/C）
    6. 选择对应层级的 DRG
    """

    def __init__(self, data_dir: Optional[str] = None):
        """初始化引擎

        Args:
            data_dir: 数据目录路径
        """
        self.rule_loader = RuleLoader(data_dir)
        self.diagnosis_matcher = DiagnosisMatcher(data_dir)
        self.procedure_matcher = ProcedureMatcher(data_dir)
        self.cc_mcc_judge = CC_MCC_Judge(self.rule_loader)

        # 预加载数据
        self.rule_loader.load_mdc_data()
        self.rule_loader.load_adrg_data()
        self.rule_loader.load_drg_data()

    def group(
        self,
        main_diagnosis: dict,
        secondary_diagnoses: Optional[list[dict]] = None,
        procedures: Optional[list[dict]] = None,
    ) -> GroupResult:
        """执行 DRG 分组

        Args:
            main_diagnosis: 主诊断，格式为 {"code": "I21.0", "name": "急性前壁心肌梗死"}
            secondary_diagnoses: 次诊断列表，格式为 [{"code": "I10", "name": "原发性高血压"}, ...]
            procedures: 手术操作列表，格式为 [{"code": "36.06", "name": "经皮冠状动脉药物洗脱支架植入术"}, ...]

        Returns:
            GroupResult 分组结果
        """
        secondary_diagnoses = secondary_diagnoses or []
        procedures = procedures or []

        # Step 1: 主诊断匹配 MDC
        mdc_info = self.diagnosis_matcher.match_mdc(main_diagnosis.get("code", ""))
        if mdc_info is None:
            return GroupResult(
                success=False,
                error_message=f"无法匹配主诊断: {main_diagnosis.get('code')}",
            )

        mdc_code = mdc_info.get("code")
        mdc_name = mdc_info.get("name")

        # Step 2: 主诊断匹配 ADRG
        adrg_info = self.diagnosis_matcher.match_adrg(main_diagnosis.get("code", ""))
        if adrg_info is None:
            return GroupResult(
                success=False,
                mdc_code=mdc_code,
                mdc_name=mdc_name,
                error_message=f"无法匹配主诊断对应的 ADRG: {main_diagnosis.get('code')}",
            )

        # 默认按诊断匹配
        default_adrg_code = adrg_info.get("code")
        default_adrg_name = adrg_info.get("name")

        # Step 3: 如果有手术操作，尝试手术匹配 ADRG
        matched_adrg_code = None
        matched_adrg_name = None
        if procedures:
            adrg_tuple = self._match_by_procedure(
                main_diagnosis, mdc_code, procedures
            )
            if adrg_tuple is not None:
                matched_adrg_code, matched_adrg_name = adrg_tuple

        # Step 4: 确定使用的 ADRG（手术优先于诊断）
        final_adrg_code = matched_adrg_code or default_adrg_code
        final_adrg_name = matched_adrg_name or default_adrg_name
        matched_by = "procedure" if matched_adrg_code else "diagnosis"

        # Step 5: 执行完整分组（含 CC/MCC 判断和 DRG 选择）
        return self._select_drg(
            main_diagnosis,
            mdc_code,
            mdc_name,
            final_adrg_code,
            final_adrg_name,
            secondary_diagnoses,
            matched_by,
        )

    def _match_by_procedure(
        self,
        main_diagnosis: dict,
        mdc_code: str,
        procedures: list[dict],
    ) -> Optional[tuple[str, str]]:
        """根据手术操作匹配 ADRG

        手术操作可能覆盖诊断匹配的 ADRG。

        Args:
            main_diagnosis: 主诊断
            mdc_code: MDC 编码
            procedures: 手术操作列表

        Returns:
            (adrg_code, adrg_name) 或 None
        """
        # 获取该 MDC 下的所有 ADRG
        adrgs_in_mdc = self.rule_loader.get_adrgs_for_mdc(mdc_code)
        if not adrgs_in_mdc:
            return None

        # 尝试每个手术操作
        for procedure in procedures:
            proc_code = procedure.get("code", "")
            if not proc_code:
                continue

            # 匹配手术到 ADRG
            matched_adrgs = self.procedure_matcher.match_adrg(proc_code)
            for matched in matched_adrgs:
                adrg_code = matched.get("code")

                # 检查该 ADRG 是否在当前 MDC 下
                adrg_in_mdc = any(a.get("code") == adrg_code for a in adrgs_in_mdc)
                if not adrg_in_mdc:
                    continue

                # 获取 ADRG 名称
                adrg_info = self.rule_loader.get_adrg_by_code(adrg_code)
                adrg_name = adrg_info.get("name") if adrg_info else ""

                return (adrg_code, adrg_name)

        # 没有找到匹配的手术
        return None

    def _select_drg(
        self,
        main_diagnosis: dict,
        mdc_code: str,
        mdc_name: str,
        adrg_code: str,
        adrg_name: str,
        secondary_diagnoses: list[dict],
        matched_by: str = "diagnosis",
    ) -> GroupResult:
        """根据诊断匹配分组（无手术操作）

        Args:
            main_diagnosis: 主诊断
            mdc_code: MDC 编码
            mdc_name: MDC 名称
            adrg_code: ADRG 编码
            adrg_name: ADRG 名称
            secondary_diagnoses: 次诊断列表

        Returns:
            GroupResult 分组结果
        """
        # 获取该 ADRG 下的所有 DRG
        drgs = self.rule_loader.get_drgs_for_adrg(adrg_code)
        if not drgs:
            return GroupResult(
                success=False,
                mdc_code=mdc_code,
                mdc_name=mdc_name,
                adrg_code=adrg_code,
                adrg_name=adrg_name,
                error_message=f"ADRG {adrg_code} 下无 DRG",
            )

        # 判断次诊断的 CC/MCC（限定在目标 ADRG 范围内）
        cc_mcc_judgments = self.cc_mcc_judge.judge(secondary_diagnoses, adrg_code)
        tier = self.cc_mcc_judge.determine_tier(cc_mcc_judgments)

        # 选择对应层级的 DRG
        # 层级标识: A=严重并发症, B=并发症, C=无并发症
        tier_suffix_map = {"A": "A", "B": "B", "C": "C"}

        selected_drg = None
        for drg in drgs:
            drg_code = drg.get("code", "")
            # DRG 编码最后一位是层级标识
            if drg_code.endswith(tier_suffix_map.get(tier, "C")):
                selected_drg = drg
                break

        # 如果没有精确匹配的层级，选择最接近的（优先 A > B > C）
        if selected_drg is None:
            tier_priority = ["A", "B", "C"]
            tier_idx = tier_priority.index(tier) if tier in tier_priority else 2

            for i in range(tier_idx, len(tier_priority)):
                for drg in drgs:
                    if drg.get("code", "").endswith(tier_priority[i]):
                        selected_drg = drg
                        break
                if selected_drg:
                    break

        # 如果仍然没有，尝试选择 B 层（并发症）
        if selected_drg is None:
            for drg in drgs:
                if drg.get("code", "").endswith("B"):
                    selected_drg = drg
                    break

        # 如果还是没有，选择 C 层
        if selected_drg is None:
            selected_drg = drgs[0] if drgs else None

        if selected_drg is None:
            return GroupResult(
                success=False,
                mdc_code=mdc_code,
                mdc_name=mdc_name,
                adrg_code=adrg_code,
                adrg_name=adrg_name,
                error_message="无法确定最终 DRG",
            )

        # 计算预估收入
        weight = selected_drg.get("weight", 0.0)
        rate = self.rule_loader.get_default_rate()
        estimated_income = weight * rate

        return GroupResult(
            success=True,
            mdc_code=mdc_code,
            mdc_name=mdc_name,
            adrg_code=adrg_code,
            adrg_name=adrg_name,
            drg_code=selected_drg.get("code"),
            drg_name=selected_drg.get("name"),
            weight=weight,
            rate=rate,
            estimated_income=estimated_income,
            tier=tier,
            cc_mcc_detail=cc_mcc_judgments,
            matched_by=matched_by,
        )

    def _get_mdc_name(self, mdc_code: str) -> str:
        """获取 MDC 名称"""
        mdc_names = {
            "MDC01": "神经系统疾病及功能障碍",
            "MDC05": "循环系统疾病及功能障碍",
            "MDC06": "消化系统疾病及功能障碍",
            "MDC08": "骨骼、关节、结缔组织疾病及功能障碍",
            "MDC14": "妊娠、分娩及产褥期",
        }
        return mdc_names.get(mdc_code, "")

    def get_weight(self, drg_code: str) -> Optional[float]:
        """获取指定 DRG 的权重

        Args:
            drg_code: DRG 编码，如 "FJ31A"

        Returns:
            权重值，未找到返回 None
        """
        drg = self.rule_loader.get_drg_by_code(drg_code)
        if drg is None:
            return None
        return drg.get("weight")

    def get_rate(self) -> float:
        """获取当前费率配置

        Returns:
            当前费率
        """
        return self.rule_loader.get_default_rate()

    def get_estimated_income(self, drg_code: str, rate: Optional[float] = None) -> Optional[float]:
        """获取指定 DRG 的预估收入

        Args:
            drg_code: DRG 编码，如 "FJ31A"
            rate: 费率（可选，默认使用配置费率）

        Returns:
            预估收入，未找到 DRG 返回 None
        """
        weight = self.get_weight(drg_code)
        if weight is None:
            return None

        if rate is None:
            rate = self.get_rate()

        return weight * rate

    def calculate_income(
        self,
        weight: float,
        rate: Optional[float] = None,
    ) -> float:
        """根据权重和费率计算预估收入

        Args:
            weight: DRG 权重
            rate: 费率（可选，默认使用配置费率）

        Returns:
            预估收入
        """
        if rate is None:
            rate = self.get_rate()
        return weight * rate

    def group_with_calculation(
        self,
        main_diagnosis: dict,
        secondary_diagnoses: Optional[list[dict]] = None,
        procedures: Optional[list[dict]] = None,
        custom_rate: Optional[float] = None,
    ) -> GroupResult:
        """执行分组并计算收入（带自定义费率）

        Args:
            main_diagnosis: 主诊断
            secondary_diagnoses: 次诊断列表
            procedures: 手术操作列表
            custom_rate: 自定义费率（可选）

        Returns:
            GroupResult 分组结果
        """
        result = self.group(main_diagnosis, secondary_diagnoses, procedures)

        if result.success and custom_rate is not None:
            result.rate = custom_rate
            result.estimated_income = result.weight * custom_rate if result.weight else 0.0

        return result

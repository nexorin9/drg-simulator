"""CC/MCC 判断模块单元测试"""

import pytest
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cc_mcc_judge import CC_MCC_Judge, DiagnosisJudgment
from src.rules_loader import RuleLoader


class TestDiagnosisJudgment:
    """DiagnosisJudgment 类测试"""

    def test_to_dict(self):
        """测试转换为字典"""
        judgment = DiagnosisJudgment("I10", "原发性高血压", "CC", "ES31A")
        result = judgment.to_dict()
        assert result == {
            "code": "I10",
            "name": "原发性高血压",
            "judgment": "CC",
            "matched_drg": "ES31A",
        }

    def test_to_dict_no_matched_drg(self):
        """测试无匹配 DRG 时转换为字典"""
        judgment = DiagnosisJudgment("Z99.9", "未知诊断", "None")
        result = judgment.to_dict()
        assert result == {
            "code": "Z99.9",
            "name": "未知诊断",
            "judgment": "None",
            "matched_drg": None,
        }

    def test_repr(self):
        """测试 __repr__ 方法"""
        judgment = DiagnosisJudgment("I10", "原发性高血压", "CC")
        assert repr(judgment) == "DiagnosisJudgment(I10, 原发性高血压, CC)"


class TestCCMCCJudgeInit:
    """CC_MCC_Judge 初始化测试"""

    def test_init_with_rule_loader(self):
        """使用指定的 RuleLoader 初始化"""
        rule_loader = RuleLoader()
        judge = CC_MCC_Judge(rule_loader)
        assert judge.rule_loader is rule_loader

    def test_init_without_rule_loader(self):
        """不指定 RuleLoader 时自动创建"""
        judge = CC_MCC_Judge()
        assert judge.rule_loader is not None


class TestCCMCCJudgeIndex:
    """CC_MCC_Judge 索引构建测试"""

    def test_build_index(self):
        """测试索引构建"""
        judge = CC_MCC_Judge()
        judge._build_index()
        assert judge._indexed is True

    def test_get_all_mcc_codes(self):
        """测试获取所有 MCC 编码"""
        judge = CC_MCC_Judge()
        mcc_codes = judge.get_all_mcc_codes()
        assert len(mcc_codes) > 0
        # 检查常见 MCC
        assert "I21.9" in mcc_codes  # 急性心肌梗死

    def test_get_all_cc_codes(self):
        """测试获取所有 CC 编码"""
        judge = CC_MCC_Judge()
        cc_codes = judge.get_all_cc_codes()
        assert len(cc_codes) > 0
        # 检查常见 CC
        assert "I10" in cc_codes  # 原发性高血压

    def test_is_mcc(self):
        """测试 is_mcc 方法"""
        judge = CC_MCC_Judge()
        assert judge.is_mcc("I21.9") is True  # 急性心肌梗死
        assert judge.is_mcc("I10") is False  # 高血压是 CC 不是 MCC

    def test_is_cc(self):
        """测试 is_cc 方法"""
        judge = CC_MCC_Judge()
        assert judge.is_cc("I10") is True  # 原发性高血压是 CC
        assert judge.is_cc("I21.9") is False  # 急性心肌梗死只在 MCC 中

    def test_is_complication(self):
        """测试 is_complication 方法"""
        judge = CC_MCC_Judge()
        assert judge.is_complication("I10") is True  # CC
        assert judge.is_complication("I21.9") is True  # MCC
        assert judge.is_complication("Z99.9") is False  # 非并发症


class TestCCMCCJudgeJudgment:
    """CC_MCC_Judge 判断测试"""

    def test_judge_mcc(self):
        """测试 MCC 判断"""
        judge = CC_MCC_Judge()
        diagnoses = [{"code": "I21.9", "name": "急性心肌梗死"}]
        results = judge.judge(diagnoses)

        assert len(results) == 1
        assert results[0].judgment == "MCC"
        assert results[0].code == "I21.9"

    def test_judge_cc(self):
        """测试 CC 判断"""
        judge = CC_MCC_Judge()
        diagnoses = [{"code": "I10", "name": "原发性高血压"}]
        results = judge.judge(diagnoses)

        assert len(results) == 1
        assert results[0].judgment == "CC"
        assert results[0].code == "I10"

    def test_judge_none(self):
        """测试无并发症判断"""
        judge = CC_MCC_Judge()
        diagnoses = [{"code": "Z99.9", "name": "未知诊断"}]
        results = judge.judge(diagnoses)

        assert len(results) == 1
        assert results[0].judgment == "None"

    def test_judge_multiple(self):
        """测试多个次诊断判断"""
        judge = CC_MCC_Judge()
        diagnoses = [
            {"code": "I21.9", "name": "急性心肌梗死"},  # MCC
            {"code": "I10", "name": "原发性高血压"},  # CC
            {"code": "Z99.9", "name": "未知诊断"},  # None
        ]
        results = judge.judge(diagnoses)

        assert len(results) == 3
        assert results[0].judgment == "MCC"
        assert results[1].judgment == "CC"
        assert results[2].judgment == "None"

    def test_judge_empty_list(self):
        """测试空列表"""
        judge = CC_MCC_Judge()
        results = judge.judge([])
        assert len(results) == 0

    def test_judge_empty_code(self):
        """测试空编码"""
        judge = CC_MCC_Judge()
        diagnoses = [{"code": "", "name": "空诊断"}]
        results = judge.judge(diagnoses)
        assert len(results) == 1
        assert results[0].judgment == "None"

    def test_judge_code_normalization(self):
        """测试编码规范化（大小写、空白）"""
        judge = CC_MCC_Judge()
        # 测试小写
        diagnoses_lower = [{"code": "i10", "name": "高血压"}]
        results = judge.judge(diagnoses_lower)
        assert results[0].judgment == "CC"

        # 测试带空格
        diagnoses_space = [{"code": " I10 ", "name": "高血压"}]
        results = judge.judge(diagnoses_space)
        assert results[0].judgment == "CC"

    def test_judge_by_codes(self):
        """测试按编码列表判断"""
        judge = CC_MCC_Judge()
        codes = ["I21.9", "I10", "Z99.9"]
        results = judge.judge_by_codes(codes)

        assert len(results) == 3
        assert results[0].judgment == "MCC"
        assert results[1].judgment == "CC"
        assert results[2].judgment == "None"


class TestCCMCCJudgeCount:
    """CC/MCC 计数测试"""

    def test_get_mcc_count(self):
        """测试获取 MCC 数量"""
        judge = CC_MCC_Judge()
        judgments = [
            DiagnosisJudgment("I21.9", "急性心肌梗死", "MCC"),
            DiagnosisJudgment("I10", "高血压", "CC"),
            DiagnosisJudgment("Z99.9", "未知", "None"),
        ]
        assert judge.get_mcc_count(judgments) == 1

    def test_get_cc_count(self):
        """测试获取 CC 数量"""
        judge = CC_MCC_Judge()
        judgments = [
            DiagnosisJudgment("I21.9", "急性心肌梗死", "MCC"),
            DiagnosisJudgment("I10", "高血压", "CC"),
            DiagnosisJudgment("E11.9", "糖尿病", "CC"),
            DiagnosisJudgment("Z99.9", "未知", "None"),
        ]
        assert judge.get_cc_count(judgments) == 2

    def test_get_complication_count(self):
        """测试获取并发症总数"""
        judge = CC_MCC_Judge()
        judgments = [
            DiagnosisJudgment("I21.9", "急性心肌梗死", "MCC"),
            DiagnosisJudgment("I10", "高血压", "CC"),
            DiagnosisJudgment("Z99.9", "未知", "None"),
        ]
        assert judge.get_complication_count(judgments) == 2


class TestCCMCCJudgeTier:
    """DRG 层级判断测试"""

    def test_determine_tier_with_mcc(self):
        """测试有 MCC 时返回 A 层"""
        judge = CC_MCC_Judge()
        judgments = [
            DiagnosisJudgment("I21.9", "急性心肌梗死", "MCC"),
            DiagnosisJudgment("I10", "高血压", "CC"),
        ]
        assert judge.determine_tier(judgments) == "A"

    def test_determine_tier_with_cc_only(self):
        """测试只有 CC 时返回 B 层"""
        judge = CC_MCC_Judge()
        judgments = [
            DiagnosisJudgment("I10", "高血压", "CC"),
            DiagnosisJudgment("E11.9", "糖尿病", "CC"),
        ]
        assert judge.determine_tier(judgments) == "B"

    def test_determine_tier_no_complication(self):
        """测试无并发症时返回 C 层"""
        judge = CC_MCC_Judge()
        judgments = [
            DiagnosisJudgment("Z99.9", "未知", "None"),
        ]
        assert judge.determine_tier(judgments) == "C"

    def test_determine_tier_empty(self):
        """测试空列表返回 C 层"""
        judge = CC_MCC_Judge()
        assert judge.determine_tier([]) == "C"


class TestCCMCCJudgeSummary:
    """判断摘要测试"""

    def test_get_judgment_summary(self):
        """测试获取判断摘要"""
        judge = CC_MCC_Judge()
        judgments = [
            DiagnosisJudgment("I21.9", "急性心肌梗死", "MCC"),
            DiagnosisJudgment("I10", "高血压", "CC"),
            DiagnosisJudgment("Z99.9", "未知", "None"),
        ]
        summary = judge.get_judgment_summary(judgments)

        assert summary["total"] == 3
        assert summary["mcc_count"] == 1
        assert summary["cc_count"] == 1
        assert summary["none_count"] == 1
        assert summary["tier"] == "A"
        assert len(summary["details"]) == 3

    def test_get_judgment_summary_empty(self):
        """测试空列表的摘要"""
        judge = CC_MCC_Judge()
        summary = judge.get_judgment_summary([])

        assert summary["total"] == 0
        assert summary["mcc_count"] == 0
        assert summary["cc_count"] == 0
        assert summary["none_count"] == 0
        assert summary["tier"] == "C"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

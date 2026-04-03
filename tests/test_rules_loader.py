"""规则加载器单元测试"""

import pytest
import sys
from pathlib import Path

# 将 src 目录添加到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from rules_loader import RuleLoader


@pytest.fixture
def rule_loader():
    """创建 RuleLoader 实例"""
    data_dir = Path(__file__).parent.parent / "data"
    return RuleLoader(data_dir=str(data_dir))


class TestMDCLoading:
    """MDC 数据加载测试"""

    def test_load_mdc_data(self, rule_loader):
        """测试 MDC 数据加载"""
        data = rule_loader.load_mdc_data()
        assert "mdcs" in data
        assert len(data["mdcs"]) > 0

    def test_get_all_mdcs(self, rule_loader):
        """测试获取所有 MDC"""
        mdcs = rule_loader.get_all_mdcs()
        assert len(mdcs) == 5
        assert mdcs[0]["code"] == "MDC01"
        assert mdcs[0]["name"] == "神经系统疾病及功能障碍"

    def test_get_mdc_by_code(self, rule_loader):
        """测试根据编码获取 MDC"""
        mdc = rule_loader.get_mdc_by_code("MDC01")
        assert mdc is not None
        assert mdc["code"] == "MDC01"
        assert "ES31" in mdc["adrg_codes"]

    def test_get_mdc_by_code_not_found(self, rule_loader):
        """测试获取不存在的 MDC"""
        mdc = rule_loader.get_mdc_by_code("MDC99")
        assert mdc is None

    def test_mdc_summary(self, rule_loader):
        """测试 MDC 统计摘要"""
        summary = rule_loader.get_mdc_summary()
        assert summary["total_mdc_count"] == 5
        assert "MDC01" in summary["mdc_codes"]


class TestADRGLoading:
    """ADRG 数据加载测试"""

    def test_load_adrg_data(self, rule_loader):
        """测试 ADRG 数据加载"""
        data = rule_loader.load_adrg_data()
        assert "adrgs" in data
        assert len(data["adrgs"]) > 0

    def test_get_all_adrgs(self, rule_loader):
        """测试获取所有 ADRG"""
        adrgs = rule_loader.get_all_adrgs()
        assert len(adrgs) == 36  # 实际 ADRG 数量

    def test_get_adrg_by_code(self, rule_loader):
        """测试根据编码获取 ADRG"""
        adrg = rule_loader.get_adrg_by_code("ES31")
        assert adrg is not None
        assert adrg["code"] == "ES31"
        assert adrg["mdc_code"] == "MDC01"

    def test_get_adrg_by_code_not_found(self, rule_loader):
        """测试获取不存在的 ADRG"""
        adrg = rule_loader.get_adrg_by_code("XX99")
        assert adrg is None

    def test_adrg_summary(self, rule_loader):
        """测试 ADRG 统计摘要"""
        summary = rule_loader.get_adrg_summary()
        assert summary["total_adrg_count"] == 36
        assert "ES31" in summary["adrg_codes"]


class TestMDCADRGRelation:
    """MDC 与 ADRG 关联测试"""

    def test_get_adrgs_for_mdc(self, rule_loader):
        """测试获取指定 MDC 下的 ADRG 列表"""
        adrgs = rule_loader.get_adrgs_for_mdc("MDC01")
        assert len(adrgs) == 6  # MDC01 有 6 个 ADRG
        adrg_codes = [a["code"] for a in adrgs]
        assert "ES31" in adrg_codes
        assert "ES33" in adrg_codes

    def test_get_adrgs_for_mdc_not_found(self, rule_loader):
        """测试获取不存在的 MDC 的 ADRG"""
        adrgs = rule_loader.get_adrgs_for_mdc("MDC99")
        assert len(adrgs) == 0

    def test_validate_mdc_adrg_consistency(self, rule_loader):
        """测试 MDC 和 ADRG 一致性验证"""
        is_valid, errors = rule_loader.validate_mdc_adrg_consistency()
        assert is_valid is True
        assert len(errors) == 0

    def test_adrg_has_valid_mdc_reference(self, rule_loader):
        """测试每个 ADRG 都有有效的 MDC 引用"""
        for adrg in rule_loader.get_all_adrgs():
            mdc_code = adrg.get("mdc_code")
            mdc = rule_loader.get_mdc_by_code(mdc_code)
            assert mdc is not None, f"ADRG {adrg['code']} 引用了不存在的 MDC {mdc_code}"


class TestDataIntegrity:
    """数据完整性测试"""

    def test_mdc_adrg_codes_match(self, rule_loader):
        """测试 MDC 中列出的 ADRG 编码与实际 ADRG 数据一致"""
        for mdc in rule_loader.get_all_mdcs():
            mdc_code = mdc["code"]
            adrg_codes_in_mdc = mdc["adrg_codes"]

            for adrg_code in adrg_codes_in_mdc:
                adrg = rule_loader.get_adrg_by_code(adrg_code)
                assert adrg is not None, f"MDC {mdc_code} 引用的 ADRG {adrg_code} 不存在"

    def test_each_adrg_belongs_to_one_mdc(self, rule_loader):
        """测试每个 ADRG 只属于一个 MDC"""
        adrg_mdc_count = {}
        for adrg in rule_loader.get_all_adrgs():
            adrg_code = adrg["code"]
            mdc_code = adrg.get("mdc_code")
            if adrg_code not in adrg_mdc_count:
                adrg_mdc_count[adrg_code] = []
            adrg_mdc_count[adrg_code].append(mdc_code)

        for adrg_code, mdc_codes in adrg_mdc_count.items():
            assert len(mdc_codes) == 1, f"ADRG {adrg_code} 属于多个 MDC: {mdc_codes}"

    def test_adrg_has_drg_codes(self, rule_loader):
        """测试每个 ADRG 都包含 DRG 编码列表"""
        for adrg in rule_loader.get_all_adrgs():
            assert "drg_codes" in adrg
            assert len(adrg["drg_codes"]) > 0


class TestDRGLoading:
    """DRG 数据加载测试"""

    def test_load_drg_data(self, rule_loader):
        """测试 DRG 数据加载"""
        data = rule_loader.load_drg_data()
        assert "drgs" in data
        assert len(data["drgs"]) > 0

    def test_get_all_drgs(self, rule_loader):
        """测试获取所有 DRG"""
        drgs = rule_loader.get_all_drgs()
        assert len(drgs) == 78

    def test_get_drg_by_code(self, rule_loader):
        """测试根据编码获取 DRG"""
        drg = rule_loader.get_drg_by_code("ES31A")
        assert drg is not None
        assert drg["code"] == "ES31A"
        assert drg["adrg_code"] == "ES31"
        assert drg["weight"] == 5.21

    def test_get_drg_by_code_not_found(self, rule_loader):
        """测试获取不存在的 DRG"""
        drg = rule_loader.get_drg_by_code("XX99A")
        assert drg is None

    def test_get_drgs_for_adrg(self, rule_loader):
        """测试获取指定 ADRG 下的 DRG 列表"""
        drgs = rule_loader.get_drgs_for_adrg("ES31")
        assert len(drgs) == 2
        drg_codes = [d["code"] for d in drgs]
        assert "ES31A" in drg_codes
        assert "ES31B" in drg_codes

    def test_drg_summary(self, rule_loader):
        """测试 DRG 统计摘要"""
        summary = rule_loader.get_drg_summary()
        assert summary["total_drg_count"] == 78
        assert "ES31A" in summary["drg_codes"]
        assert summary["default_rate"] == 10000

    def test_default_rate(self, rule_loader):
        """测试获取默认费率"""
        rate = rule_loader.get_default_rate()
        assert rate == 10000


class TestCCMCCLoading:
    """CC/MCC 列表加载测试"""

    def test_load_cc_mcc_data(self, rule_loader):
        """测试 CC/MCC 数据加载"""
        data = rule_loader.load_cc_mcc_data()
        assert "drgs" in data
        assert len(data["drgs"]) > 0

    def test_get_cc_mcc_for_drg(self, rule_loader):
        """测试获取指定 DRG 的 CC/MCC 列表"""
        cc_list, mcc_list = rule_loader.get_cc_mcc_for_drg("ES31A")
        assert len(cc_list) >= 3
        assert len(mcc_list) >= 1

        # 验证 CC 列表结构
        cc_codes = [c["code"] for c in cc_list]
        assert "I10" in cc_codes

        # 验证 MCC 列表结构
        mcc_codes = [m["code"] for m in mcc_list]
        assert "I21.9" in mcc_codes

    def test_get_cc_mcc_for_drg_not_found(self, rule_loader):
        """测试获取不存在 DRG 的 CC/MCC"""
        cc_list, mcc_list = rule_loader.get_cc_mcc_for_drg("XX99A")
        assert cc_list == []
        assert mcc_list == []

    def test_drg_with_empty_mcc(self, rule_loader):
        """测试只有 CC 没有 MCC 的 DRG"""
        # ES31B 只有 CC，没有 MCC
        cc_list, mcc_list = rule_loader.get_cc_mcc_for_drg("ES31B")
        assert len(cc_list) >= 1
        assert len(mcc_list) == 0

    def test_cc_list_structure(self, rule_loader):
        """测试 CC 列表结构"""
        cc_list, _ = rule_loader.get_cc_mcc_for_drg("ES31A")
        for cc in cc_list:
            assert "code" in cc
            assert "name" in cc
            assert isinstance(cc["code"], str)
            assert isinstance(cc["name"], str)

    def test_mcc_list_structure(self, rule_loader):
        """测试 MCC 列表结构"""
        _, mcc_list = rule_loader.get_cc_mcc_for_drg("ES31A")
        for mcc in mcc_list:
            assert "code" in mcc
            assert "name" in mcc
            assert isinstance(mcc["code"], str)
            assert isinstance(mcc["name"], str)


class TestDRGConsistency:
    """DRG 数据一致性测试"""

    def test_validate_drg_consistency(self, rule_loader):
        """测试 DRG 数据一致性验证"""
        is_valid, errors = rule_loader.validate_drg_consistency()
        assert is_valid is True
        assert len(errors) == 0

    def test_drg_has_valid_adrg_reference(self, rule_loader):
        """测试每个 DRG 都有有效的 ADRG 引用"""
        for drg in rule_loader.get_all_drgs():
            adrg_code = drg.get("adrg_code")
            adrg = rule_loader.get_adrg_by_code(adrg_code)
            assert adrg is not None, f"DRG {drg['code']} 引用了不存在的 ADRG {adrg_code}"

    def test_drg_has_valid_weight(self, rule_loader):
        """测试每个 DRG 都有有效的权重"""
        for drg in rule_loader.get_all_drgs():
            weight = drg.get("weight")
            assert weight is not None
            assert weight > 0

    def test_drg_has_cc_and_mcc_lists(self, rule_loader):
        """测试每个 DRG 都有 cc_list 和 mcc_list"""
        for drg in rule_loader.get_all_drgs():
            assert "cc_list" in drg
            assert "mcc_list" in drg


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

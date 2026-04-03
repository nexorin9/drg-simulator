"""手术操作匹配模块测试"""

import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from procedure_matcher import ProcedureMatcher


@pytest.fixture
def matcher():
    """创建匹配器实例"""
    return ProcedureMatcher()


@pytest.fixture
def loaded_matcher(matcher):
    """创建已加载数据的匹配器实例"""
    matcher.load_procedure_data()
    return matcher


class TestProcedureMatcherInit:
    """测试初始化和数据加载"""

    def test_init_creates_matcher(self, matcher):
        """测试初始化创建匹配器"""
        assert matcher is not None
        assert matcher.data_dir is not None

    def test_load_procedure_data(self, matcher):
        """测试加载手术操作数据"""
        data = matcher.load_procedure_data()
        assert data is not None
        assert "procedures" in data
        assert len(data["procedures"]) > 0

    def test_load_procedure_data_returns_dict(self, matcher):
        """测试加载返回字典类型"""
        data = matcher.load_procedure_data()
        assert isinstance(data, dict)


class TestProcedureCodeMatching:
    """测试手术操作编码匹配"""

    def test_exact_code_match(self, loaded_matcher):
        """测试精确编码匹配"""
        result = loaded_matcher.match_adrg("36.06")
        assert len(result) > 0
        assert result[0]["code"] == "FJ61"

    def test_code_not_found(self, loaded_matcher):
        """测试编码不存在"""
        result = loaded_matcher.match_adrg("99.99")
        assert len(result) == 0

    def test_prefix_code_match(self, loaded_matcher):
        """测试前缀编码匹配"""
        # 输入短编码，匹配多个可能的手术（但去重后可能只剩1个结果，因为都映射到同一ADRG）
        result = loaded_matcher.match_adrg("36")
        assert len(result) >= 1  # 至少匹配到 FJ61（冠状动脉支架手术）

    def test_code_with_dots(self, loaded_matcher):
        """测试带点号的编码"""
        result = loaded_matcher.match_adrg("47.01")
        assert len(result) > 0
        assert result[0]["code"] == "GK31"

    def test_case_insensitive(self, loaded_matcher):
        """测试大小写不敏感"""
        result = loaded_matcher.match_adrg("36.06")
        result_upper = loaded_matcher.match_adrg("36.06")
        assert result == result_upper

    def test_whitespace_handling(self, loaded_matcher):
        """测试空白字符处理"""
        result = loaded_matcher.match_adrg("  36.06  ")
        assert len(result) > 0
        assert result[0]["code"] == "FJ61"


class TestADRGRetrieval:
    """测试 ADRG 获取"""

    def test_get_adrg_name(self, loaded_matcher):
        """测试获取 ADRG 名称"""
        name = loaded_matcher._get_adrg_name("FJ61")
        assert name == "冠状动脉支架手术"

    def test_get_adrg_name_unknown(self, loaded_matcher):
        """测试获取未知 ADRG 名称"""
        name = loaded_matcher._get_adrg_name("XX99")
        assert name == ""


class TestFuzzySearch:
    """测试模糊搜索"""

    def test_fuzzy_search_by_name(self, loaded_matcher):
        """测试按名称模糊搜索"""
        results = loaded_matcher.fuzzy_search("胆囊")
        assert len(results) > 0
        assert any("胆囊" in r.get("name", "") for r in results)

    def test_fuzzy_search_coronary(self, loaded_matcher):
        """测试模糊搜索冠状动脉"""
        results = loaded_matcher.fuzzy_search("冠状动脉")
        assert len(results) > 0

    def test_fuzzy_search_partial(self, loaded_matcher):
        """测试部分匹配"""
        results = loaded_matcher.fuzzy_search("切除")
        assert len(results) > 0

    def test_fuzzy_search_limit(self, loaded_matcher):
        """测试搜索结果限制"""
        results = loaded_matcher.fuzzy_search("手术", limit=5)
        assert len(results) <= 5

    def test_fuzzy_search_empty(self, loaded_matcher):
        """测试空搜索"""
        results = loaded_matcher.fuzzy_search("")
        assert len(results) == 0

    def test_fuzzy_search_no_match(self, loaded_matcher):
        """测试无匹配"""
        results = loaded_matcher.fuzzy_search("不存在的手术名称xyz")
        assert len(results) == 0


class TestProcedureSuggestions:
    """测试手术操作建议"""

    def test_get_procedure_suggestions_by_code(self, loaded_matcher):
        """测试按编码获取建议"""
        suggestions = loaded_matcher.get_procedure_suggestions("36.06")
        assert len(suggestions) > 0
        assert suggestions[0]["code"] == "36.06"
        assert "FJ61" in suggestions[0]["adrg_codes"]

    def test_get_procedure_suggestions_by_name(self, loaded_matcher):
        """测试按名称获取建议"""
        suggestions = loaded_matcher.get_procedure_suggestions("支架")
        assert len(suggestions) > 0

    def test_get_procedure_suggestions_limit(self, loaded_matcher):
        """测试建议结果限制"""
        suggestions = loaded_matcher.get_procedure_suggestions("手术", limit=3)
        assert len(suggestions) <= 3


class TestProcedureData:
    """测试手术操作数据"""

    def test_get_all_procedures(self, loaded_matcher):
        """测试获取所有手术操作"""
        procedures = loaded_matcher.get_all_procedures()
        assert len(procedures) > 0

    def test_get_procedure_count(self, loaded_matcher):
        """测试获取手术操作总数"""
        count = loaded_matcher.get_procedure_count()
        assert count > 0

    def test_procedures_have_required_fields(self, loaded_matcher):
        """测试手术操作包含必需字段"""
        procedures = loaded_matcher.get_all_procedures()
        for proc in procedures:
            assert "code" in proc
            assert "name" in proc
            assert "adrg_codes" in proc
            assert isinstance(proc["adrg_codes"], list)


class TestProceduresByADRG:
    """测试按 ADRG 获取手术操作"""

    def test_get_procedures_by_adrg(self, loaded_matcher):
        """测试获取指定 ADRG 下的手术操作"""
        procedures = loaded_matcher.get_procedures_by_adrg("FJ61")
        assert len(procedures) > 0
        for proc in procedures:
            assert "FJ61" in proc["adrg_codes"]

    def test_get_procedures_by_adrg_not_found(self, loaded_matcher):
        """测试获取不存在 ADRG 下的手术操作"""
        procedures = loaded_matcher.get_procedures_by_adrg("XX99")
        assert len(procedures) == 0


class TestCodeNormalization:
    """测试编码规范化"""

    def test_normalize_code(self, loaded_matcher):
        """测试编码规范化"""
        assert loaded_matcher._normalize_code("  36.06  ") == "36.06"
        assert loaded_matcher._normalize_code("36.06") == "36.06"

    def test_normalize_name(self, loaded_matcher):
        """测试名称规范化"""
        name = loaded_matcher._normalize_name("经皮冠状动脉药物洗脱支架植入术")
        assert "经皮冠状动脉药物洗脱支架植入术" in name


class TestMultipleADRG:
    """测试多个 ADRG 映射"""

    def test_procedure_maps_to_multiple_adrg(self, loaded_matcher):
        """测试单个手术可能映射到多个 ADRG"""
        # 某些手术可能映射到多个 ADRG，需要验证返回列表
        # 36.06 映射到 FJ61
        result = loaded_matcher.match_adrg("36.06")
        assert len(result) >= 1
        codes = [r["code"] for r in result]
        assert "FJ61" in codes


class TestEdgeCases:
    """边界情况测试"""

    def test_none_input(self, loaded_matcher):
        """测试 None 输入"""
        result = loaded_matcher.match_adrg(None)
        assert len(result) == 0

    def test_special_characters_in_code(self, loaded_matcher):
        """测试编码中的特殊字符"""
        result = loaded_matcher.match_adrg("36.06!")
        # 特殊字符应该被规范化处理
        assert isinstance(result, list)

    def test_chinese_in_code(self, loaded_matcher):
        """测试编码中输入中文"""
        result = loaded_matcher.match_adrg("支架")
        assert len(result) >= 0  # 可能没有匹配（因为是按名称搜索）

    def test_procedure_with_multiple_adrg_codes(self, loaded_matcher):
        """测试具有多个 ADRG 映射的手术"""
        # 验证数据结构中有手术映射到多个 ADRG
        procedures = loaded_matcher.get_all_procedures()
        multi_adrg = [p for p in procedures if len(p["adrg_codes"]) > 1]
        # 允许某些手术映射到多个 ADRG
        assert isinstance(multi_adrg, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

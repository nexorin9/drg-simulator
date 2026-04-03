"""诊断匹配器单元测试"""

import pytest
from pathlib import Path
import sys

# 确保 src 目录在 Python 路径中
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from diagnosis_matcher import DiagnosisMatcher


class TestDiagnosisMatcherInit:
    """测试诊断匹配器初始化"""

    def test_default_data_dir(self):
        """测试默认数据目录"""
        matcher = DiagnosisMatcher()
        assert matcher.data_dir.name == "data"

    def test_custom_data_dir(self):
        """测试自定义数据目录"""
        custom_dir = Path("/custom/data")
        matcher = DiagnosisMatcher(data_dir=custom_dir)
        assert matcher.data_dir == custom_dir


class TestDiagnosisMatcherLoad:
    """测试诊断数据加载"""

    def test_load_diagnosis_data(self):
        """测试加载诊断数据"""
        matcher = DiagnosisMatcher()
        data = matcher.load_diagnosis_data()
        assert "diagnoses" in data
        assert len(data["diagnoses"]) > 0

    def test_diagnosis_count(self):
        """测试诊断总数"""
        matcher = DiagnosisMatcher()
        count = matcher.get_diagnosis_count()
        assert count > 0

    def test_get_all_diagnoses(self):
        """测试获取所有诊断"""
        matcher = DiagnosisMatcher()
        diagnoses = matcher.get_all_diagnoses()
        assert len(diagnoses) > 0
        # 检查诊断结构
        for diag in diagnoses[:5]:
            assert "code" in diag
            assert "name" in diag
            assert "mdc_code" in diag
            assert "adrg_code" in diag


class TestMatchMDC:
    """测试 MDC 匹配"""

    def test_match_mdc_by_exact_code(self):
        """测试精确编码匹配 MDC"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("I21.0")
        assert result is not None
        assert result["code"] == "MDC05"

    def test_match_mdc_by_prefix_code(self):
        """测试前缀编码匹配 MDC"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("I21")
        assert result is not None
        assert result["code"] == "MDC05"

    def test_match_mdc_lowercase(self):
        """测试小写编码匹配"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("i21.0")
        assert result is not None
        assert result["code"] == "MDC05"

    def test_match_mdc_with_spaces(self):
        """测试带空格的编码"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("  I21.0  ")
        assert result is not None
        assert result["code"] == "MDC05"

    def test_match_mdc_not_found(self):
        """测试未找到的情况"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("INVALID")
        assert result is None

    def test_match_mdc_cerebral_infarction(self):
        """测试脑梗死匹配"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("I63.9")
        assert result is not None
        assert result["code"] == "MDC01"

    def test_match_mdc_appendicitis(self):
        """测试阑尾炎匹配"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("K35.9")
        assert result is not None
        assert result["code"] == "MDC06"

    def test_match_mdc_fracture(self):
        """测试骨折匹配"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("S72.0")
        assert result is not None
        assert result["code"] == "MDC08"

    def test_match_mdc_pregnancy(self):
        """测试妊娠相关匹配"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("O80.0")
        assert result is not None
        assert result["code"] == "MDC14"


class TestMatchADRG:
    """测试 ADRG 匹配"""

    def test_match_adrg_by_exact_code(self):
        """测试精确编码匹配 ADRG"""
        matcher = DiagnosisMatcher()
        result = matcher.match_adrg("I21.0")
        assert result is not None
        assert result["code"] == "FJ31"

    def test_match_adrg_by_prefix_code(self):
        """测试前缀编码匹配 ADRG"""
        matcher = DiagnosisMatcher()
        result = matcher.match_adrg("I21")
        assert result is not None
        assert result["code"] == "FJ31"

    def test_match_adrg_not_found(self):
        """测试未找到的情况"""
        matcher = DiagnosisMatcher()
        result = matcher.match_adrg("INVALID")
        assert result is None

    def test_match_adrg_cerebral_infarction(self):
        """测试脑梗死匹配"""
        matcher = DiagnosisMatcher()
        result = matcher.match_adrg("I63.9")
        assert result is not None
        assert result["code"] == "ES33"


class TestFuzzySearch:
    """测试模糊搜索"""

    def test_fuzzy_search_exact(self):
        """测试精确搜索"""
        matcher = DiagnosisMatcher()
        results = matcher.fuzzy_search("心肌梗死")
        assert len(results) > 0
        assert any("心肌梗死" in r.get("name", "") for r in results)

    def test_fuzzy_search_partial(self):
        """测试部分匹配"""
        matcher = DiagnosisMatcher()
        results = matcher.fuzzy_search("脑梗")
        assert len(results) > 0
        assert any("脑梗" in r.get("name", "") for r in results)

    def test_fuzzy_search_empty_query(self):
        """测试空查询"""
        matcher = DiagnosisMatcher()
        results = matcher.fuzzy_search("")
        assert results == []

    def test_fuzzy_search_limit(self):
        """测试结果数量限制"""
        matcher = DiagnosisMatcher()
        results = matcher.fuzzy_search("手术", limit=5)
        assert len(results) <= 5

    def test_fuzzy_search_returns_diagnoses(self):
        """测试返回诊断结构"""
        matcher = DiagnosisMatcher()
        results = matcher.fuzzy_search("高血压", limit=3)
        for r in results:
            assert "code" in r
            assert "name" in r
            assert "mdc_code" in r
            assert "adrg_code" in r


class TestGetDiagnosisSuggestions:
    """测试诊断建议"""

    def test_suggestions_by_code(self):
        """测试按编码获取建议"""
        matcher = DiagnosisMatcher()
        suggestions = matcher.get_diagnosis_suggestions("I21")
        assert len(suggestions) > 0
        assert suggestions[0]["code"] == "I21.0"

    def test_suggestions_by_name(self):
        """测试按名称获取建议"""
        matcher = DiagnosisMatcher()
        suggestions = matcher.get_diagnosis_suggestions("心肌梗死")
        assert len(suggestions) > 0

    def test_suggestions_limit(self):
        """测试建议数量限制"""
        matcher = DiagnosisMatcher()
        suggestions = matcher.get_diagnosis_suggestions("手术", limit=3)
        assert len(suggestions) <= 3

    def test_suggestions_structure(self):
        """测试建议数据结构"""
        matcher = DiagnosisMatcher()
        suggestions = matcher.get_diagnosis_suggestions("高血压")
        for s in suggestions:
            assert "code" in s
            assert "name" in s
            assert "mdc_code" in s
            assert "adrg_code" in s


class TestGetDiagnosesByCategory:
    """测试按类别获取诊断"""

    def test_get_diagnoses_by_mdc(self):
        """测试按 MDC 获取诊断"""
        matcher = DiagnosisMatcher()
        diagnoses = matcher.get_diagnoses_by_mdc("MDC05")
        assert len(diagnoses) > 0
        for d in diagnoses:
            assert d["mdc_code"] == "MDC05"

    def test_get_diagnoses_by_adrg(self):
        """测试按 ADRG 获取诊断"""
        matcher = DiagnosisMatcher()
        diagnoses = matcher.get_diagnoses_by_adrg("FJ31")
        assert len(diagnoses) > 0
        for d in diagnoses:
            assert d["adrg_code"] == "FJ31"

    def test_get_diagnoses_by_invalid_mdc(self):
        """测试无效 MDC"""
        matcher = DiagnosisMatcher()
        diagnoses = matcher.get_diagnoses_by_mdc("INVALID")
        assert diagnoses == []


class TestCodeNormalization:
    """测试编码规范化"""

    def test_uppercase_conversion(self):
        """测试大写转换"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("i21.0")
        assert result is not None
        assert result["code"] == "MDC05"

    def test_whitespace_stripping(self):
        """测试去空格"""
        matcher = DiagnosisMatcher()
        result = matcher.match_mdc("  I21.0  ")
        assert result is not None
        assert result["code"] == "MDC05"

    def test_dot_separator_handling(self):
        """测试点号分隔符处理"""
        matcher = DiagnosisMatcher()
        # I21 vs I21.0 应该都能匹配到
        result1 = matcher.match_mdc("I21")
        result2 = matcher.match_mdc("I21.0")
        assert result1 is not None
        assert result2 is not None
        assert result1["code"] == result2["code"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
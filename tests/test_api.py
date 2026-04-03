"""API 集成测试

测试 Web API 端点功能。
"""

import pytest
from fastapi.testclient import TestClient

from src.web import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


class TestSimulateEndpoint:
    """测试 /api/v1/simulate 端点"""

    def test_simulate_basic(self, client):
        """测试基本分组模拟"""
        response = client.post(
            "/api/v1/simulate",
            json={
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [],
                "procedures": []
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "code" in data
        assert "name" in data
        assert "weight" in data
        assert "rate" in data
        assert "estimated_income" in data
        assert data["code"] == "FJ31C"  # 无并发症的急性心梗

    def test_simulate_with_secondary(self, client):
        """测试带次诊断的分组"""
        response = client.post(
            "/api/v1/simulate",
            json={
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [
                    {"code": "I10", "name": "原发性高血压"}
                ],
                "procedures": []
            }
        )
        assert response.status_code == 200
        data = response.json()
        # 高血压是 CC，应该分组到 B 层
        assert data["code"] == "FJ31B"

    def test_simulate_with_procedure(self, client):
        """测试带手术操作的分组"""
        response = client.post(
            "/api/v1/simulate",
            json={
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [],
                "procedures": [
                    {"code": "36.06", "name": "经皮冠状动脉药物洗脱支架植入术"}
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        # 带支架应该分组到 FJ61（无并发症所以是 C 层）
        assert data["code"] == "FJ61C"

    def test_simulate_with_mcc(self, client):
        """测试带 MCC 的分组"""
        response = client.post(
            "/api/v1/simulate",
            json={
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [
                    {"code": "E11.9", "name": "2型糖尿病"}
                ],
                "procedures": []
            }
        )
        assert response.status_code == 200
        data = response.json()
        # 糖尿病是 CC（不是 MCC），应该分组到 B 层
        assert data["code"] == "FJ31B"

    def test_simulate_invalid_diagnosis(self, client):
        """测试无效诊断"""
        response = client.post(
            "/api/v1/simulate",
            json={
                "main_diagnosis": {"code": "INVALID", "name": "无效诊断"},
                "secondary_diagnoses": [],
                "procedures": []
            }
        )
        assert response.status_code == 400

    def test_simulate_empty_request(self, client):
        """测试空请求"""
        response = client.post("/api/v1/simulate", json={})
        assert response.status_code == 422  # Validation error


class TestCompareEndpoint:
    """测试 /api/v1/compare 端点"""

    def test_compare_basic(self, client):
        """测试基本对比"""
        response = client.post(
            "/api/v1/compare",
            json={
                "combinations": [
                    {
                        "id": "1",
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [],
                        "procedures": []
                    },
                    {
                        "id": "2",
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [
                            {"code": "I10", "name": "原发性高血压"}
                        ],
                        "procedures": []
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert len(data["results"]) == 2
        assert "income_diff" in data

    def test_compare_with_procedure_diff(self, client):
        """测试手术操作差异对比"""
        response = client.post(
            "/api/v1/compare",
            json={
                "combinations": [
                    {
                        "id": "1",
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [],
                        "procedures": [
                            {"code": "36.06", "name": "支架植入"}
                        ]
                    },
                    {
                        "id": "2",
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [],
                        "procedures": [
                            {"code": "36.07", "name": "另一个支架"}
                        ]
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 2

    def test_compare_less_than_two(self, client):
        """测试少于两个组合时的错误"""
        response = client.post(
            "/api/v1/compare",
            json={
                "combinations": [
                    {
                        "id": "1",
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [],
                        "procedures": []
                    }
                ]
            }
        )
        assert response.status_code == 400
        assert "至少需要 2 个诊断组合" in response.json()["detail"]

    def test_compare_more_than_five(self, client):
        """测试超过五个组合时的错误"""
        response = client.post(
            "/api/v1/compare",
            json={
                "combinations": [
                    {
                        "id": str(i),
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [],
                        "procedures": []
                    }
                    for i in range(6)
                ]
            }
        )
        assert response.status_code == 400
        assert "最多支持 5 个诊断组合" in response.json()["detail"]

    def test_compare_income_diff(self, client):
        """测试收入差异计算"""
        response = client.post(
            "/api/v1/compare",
            json={
                "combinations": [
                    {
                        "id": "1",
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [],
                        "procedures": []
                    },
                    {
                        "id": "2",
                        "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                        "secondary_diagnoses": [
                            {"code": "E11.9", "name": "2型糖尿病"}
                        ],
                        "procedures": []
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        # A 层和 C 层之间应该有收入差异
        assert data["income_diff"] > 0


class TestHealthEndpoint:
    """测试 /health 端点"""

    def test_health_check(self, client):
        """测试健康检查"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "drg-simulator-api"


class TestRootEndpoint:
    """测试根路径端点"""

    def test_root_redirect(self, client):
        """测试根路径重定向"""
        response = client.get("/", follow_redirects=True)
        # 可能返回 404（静态文件不存在）但不应该返回服务器错误
        assert response.status_code in [200, 404]


class TestMDCEndpoint:
    """测试 /api/v1/mdcs 端点"""

    def test_list_mdcs(self, client):
        """测试获取 MDC 列表"""
        response = client.get("/api/v1/mdcs")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 5  # 至少有 5 个 MDC
        # 检查第一个 MDC 的结构
        mdc = data[0]
        assert "code" in mdc
        assert "name" in mdc
        assert "adrg_count" in mdc
        assert mdc["code"] == "MDC01"

    def test_list_mdcs_returns_all(self, client):
        """测试返回所有 MDC"""
        response = client.get("/api/v1/mdcs")
        assert response.status_code == 200
        data = response.json()
        codes = [m["code"] for m in data]
        assert "MDC01" in codes
        assert "MDC05" in codes
        assert "MDC06" in codes
        assert "MDC08" in codes
        assert "MDC14" in codes


class TestADRGEndpoint:
    """测试 /api/v1/adrgs/{mdc_code} 端点"""

    def test_list_adrgs_for_mdc01(self, client):
        """测试获取 MDC01 下的 ADRG 列表"""
        response = client.get("/api/v1/adrgs/MDC01")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 6  # MDC01 has 6 ADRG after data expansion
        adrg = data[0]
        assert "code" in adrg
        assert "name" in adrg
        assert "mdc_code" in adrg
        assert "drg_count" in adrg
        assert adrg["mdc_code"] == "MDC01"

    def test_list_adrgs_for_mdc05(self, client):
        """测试获取 MDC05 下的 ADRG 列表"""
        response = client.get("/api/v1/adrgs/MDC05")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 7  # MDC05 has 7 ADRG after data expansion (added FL31, FM31)

    def test_list_adrgs_with_short_code(self, client):
        """测试使用短编码查询（如 01 而不是 MDC01）"""
        response = client.get("/api/v1/adrgs/01")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 6  # MDC01 has 6 ADRG after data expansion

    def test_list_adrgs_invalid_mdc(self, client):
        """测试无效 MDC 编码"""
        response = client.get("/api/v1/adrgs/MDC99")
        assert response.status_code == 404
        assert "不存在" in response.json()["detail"]


class TestDRGEndpoint:
    """测试 /api/v1/drgs/{adrg_code} 端点"""

    def test_list_drgs_for_es31(self, client):
        """测试获取 ES31 下的 DRG 列表"""
        response = client.get("/api/v1/drgs/ES31")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2  # ES31 至少有 2 个 DRG
        drg = data[0]
        assert "code" in drg
        assert "name" in drg
        assert "adrg_code" in drg
        assert "weight" in drg
        assert "has_mcc" in drg
        assert "has_cc" in drg
        assert drg["adrg_code"] == "ES31"

    def test_list_drgs_for_fj31(self, client):
        """测试获取 FJ31 下的 DRG 列表"""
        response = client.get("/api/v1/drgs/FJ31")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2

    def test_list_drgs_invalid_adrg(self, client):
        """测试无效 ADRG 编码"""
        response = client.get("/api/v1/drgs/XX99")
        assert response.status_code == 404
        assert "不存在" in response.json()["detail"]


class TestDiagnosisSearchEndpoint:
    """测试 /api/v1/diagnoses/search 端点"""

    def test_search_diagnoses_by_code(self, client):
        """测试按编码搜索诊断"""
        response = client.get("/api/v1/diagnoses/search", params={"q": "I21"})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        diag = data[0]
        assert "code" in diag
        assert "name" in diag
        assert "mdc_code" in diag
        assert "mdc_name" in diag
        assert "adrg_code" in diag
        assert "adrg_name" in diag

    def test_search_diagnoses_by_name(self, client):
        """测试按名称搜索诊断"""
        response = client.get("/api/v1/diagnoses/search", params={"q": "心肌"})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_search_diagnoses_with_limit(self, client):
        """测试搜索结果数量限制"""
        response = client.get("/api/v1/diagnoses/search", params={"q": "I", "limit": 3})
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3

    def test_search_diagnoses_empty_query(self, client):
        """测试空查询"""
        response = client.get("/api/v1/diagnoses/search", params={"q": ""})
        assert response.status_code == 200
        data = response.json()
        assert data == []


class TestProcedureSearchEndpoint:
    """测试 /api/v1/procedures/search 端点"""

    def test_search_procedures_by_code(self, client):
        """测试按编码搜索手术操作"""
        response = client.get("/api/v1/procedures/search", params={"q": "36"})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        proc = data[0]
        assert "code" in proc
        assert "name" in proc
        assert "adrg_codes" in proc
        assert isinstance(proc["adrg_codes"], list)

    def test_search_procedures_by_name(self, client):
        """测试按名称搜索手术操作"""
        response = client.get("/api/v1/procedures/search", params={"q": "支架"})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_search_procedures_with_limit(self, client):
        """测试搜索结果数量限制"""
        response = client.get("/api/v1/procedures/search", params={"q": "36", "limit": 2})
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 2

    def test_search_procedures_empty_query(self, client):
        """测试空查询"""
        response = client.get("/api/v1/procedures/search", params={"q": ""})
        assert response.status_code == 200
        data = response.json()
        assert data == []

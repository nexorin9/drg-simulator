"""Web API 服务

使用 FastAPI 框架构建 DRG 模拟器的 Web API 服务。
"""

import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field


# ============ API 数据模型 ============


class DiagnosisItem(BaseModel):
    """诊断项目模型"""
    code: str = Field(..., description="诊断编码（ICD-10）")
    name: str = Field(..., description="诊断名称")


class ProcedureItem(BaseModel):
    """手术操作模型"""
    code: str = Field(..., description="手术操作编码（ICD-9-CM-3）")
    name: str = Field(..., description="手术操作名称")


class CCMCCDetail(BaseModel):
    """CC/MCC 判定详情"""
    diagnosis_code: str = Field(..., description="诊断编码")
    diagnosis_name: str = Field(..., description="诊断名称")
    level: str = Field(..., description="CC/MCC 等级: none/cc/mcc")


class DRGResult(BaseModel):
    """DRG 分组结果模型"""
    code: str = Field(..., description="DRG 编码")
    name: str = Field(..., description="DRG 名称")
    weight: float = Field(..., description="DRG 权重")
    rate: float = Field(..., description="费率（元）")
    estimated_income: float = Field(..., description="预估收入（元）")
    cc_mcc_detail: list[CCMCCDetail] = Field(default_factory=list, description="CC/MCC 判定详情")
    mdc_code: Optional[str] = Field(None, description="MDC 编码")
    mdc_name: Optional[str] = Field(None, description="MDC 名称")
    adrg_code: Optional[str] = Field(None, description="ADRG 编码")
    adrg_name: Optional[str] = Field(None, description="ADRG 名称")


class DiagnosisCombination(BaseModel):
    """诊断组合模型（用于对比）"""
    id: str = Field(..., description="组合唯一标识")
    main_diagnosis: DiagnosisItem = Field(..., description="主诊断")
    secondary_diagnoses: list[DiagnosisItem] = Field(default_factory=list, description="次诊断列表")
    procedures: list[ProcedureItem] = Field(default_factory=list, description="手术操作列表")


class SimulateRequest(BaseModel):
    """单次分组模拟请求"""
    main_diagnosis: DiagnosisItem = Field(..., description="主诊断")
    secondary_diagnoses: list[DiagnosisItem] = Field(default_factory=list, description="次诊断列表")
    procedures: list[ProcedureItem] = Field(default_factory=list, description="手术操作列表")


class CompareRequest(BaseModel):
    """多组合对比请求"""
    combinations: list[DiagnosisCombination] = Field(..., description="诊断组合列表（2-5个）")


class DifferenceItem(BaseModel):
    """差异项模型"""
    combination_id: str = Field(..., description="组合ID")
    field: str = Field(..., description="差异字段")
    value: str = Field(..., description="差异值")


class CompareResult(BaseModel):
    """对比结果模型"""
    results: list[DRGResult] = Field(..., description="各组合的分组结果")
    differences: list[DifferenceItem] = Field(default_factory=list, description="差异分析列表")
    income_diff: float = Field(..., description="最高与最低收入差值（元）")


class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    detail: Optional[str] = Field(None, description="详细错误信息")


class MDCInfo(BaseModel):
    """MDC 信息模型"""
    code: str = Field(..., description="MDC 编码")
    name: str = Field(..., description="MDC 名称")
    adrg_count: int = Field(..., description="ADRG 数量")


class ADRGInfo(BaseModel):
    """ADRG 信息模型"""
    code: str = Field(..., description="ADRG 编码")
    name: str = Field(..., description="ADRG 名称")
    mdc_code: str = Field(..., description="所属 MDC 编码")
    drg_count: int = Field(..., description="DRG 数量")


class DRGInfo(BaseModel):
    """DRG 信息模型"""
    code: str = Field(..., description="DRG 编码")
    name: str = Field(..., description="DRG 名称")
    adrg_code: str = Field(..., description="所属 ADRG 编码")
    weight: float = Field(..., description="DRG 权重")
    has_mcc: bool = Field(..., description="是否包含 MCC")
    has_cc: bool = Field(..., description="是否包含 CC")


class DiagnosisSearchResult(BaseModel):
    """诊断搜索结果模型"""
    code: str = Field(..., description="诊断编码")
    name: str = Field(..., description="诊断名称")
    mdc_code: str = Field(..., description="所属 MDC 编码")
    mdc_name: str = Field(..., description="MDC 名称")
    adrg_code: str = Field(..., description="所属 ADRG 编码")
    adrg_name: str = Field(..., description="ADRG 名称")


class ProcedureSearchResult(BaseModel):
    """手术操作搜索结果模型"""
    code: str = Field(..., description="手术操作编码")
    name: str = Field(..., description="手术操作名称")
    adrg_codes: list[str] = Field(..., description="对应的 ADRG 编码列表")


# 获取当前文件所在目录
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# 项目根目录
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
# 静态文件目录
STATIC_DIR = os.path.join(PROJECT_ROOT, "static")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print("DRG Simulator API 启动中...")
    yield
    # 关闭时
    print("DRG Simulator API 关闭中...")


# 创建 FastAPI 应用
app = FastAPI(
    title="DRG诊断选择实时分组模拟器",
    description="帮助临床医生在填写诊断时，实时模拟不同主次诊断组合的DRG分组结果和医保收入差异。基于CN-DRG/CHS-DRG规则，支持诊断组合对比，输出分组结果、权重和预估收入。",
    version="0.1.0",
    lifespan=lifespan,
)

# 配置 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
else:
    print(f"警告: 静态文件目录 {STATIC_DIR} 不存在")


@app.get("/")
async def root():
    """根路径重定向到 index.html"""
    return RedirectResponse(url="/static/index.html")


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy", "service": "drg-simulator-api"}


# ============ API 端点 ============

# 全局引擎和对比器实例（延迟初始化）
_engine: Optional["DRGEngine"] = None
_comparator: Optional["Comparator"] = None


def get_engine() -> "DRGEngine":
    """获取或创建 DRG 引擎实例"""
    global _engine
    if _engine is None:
        from .engine import DRGEngine
        _engine = DRGEngine()
    return _engine


def get_comparator() -> "Comparator":
    """获取或创建对比器实例"""
    global _comparator
    if _comparator is None:
        from .comparator import Comparator
        _comparator = Comparator(get_engine())
    return _comparator


_diagnosis_matcher: Optional["DiagnosisMatcher"] = None
_procedure_matcher: Optional["ProcedureMatcher"] = None


def get_diagnosis_matcher() -> "DiagnosisMatcher":
    """获取或创建诊断匹配器实例"""
    global _diagnosis_matcher
    if _diagnosis_matcher is None:
        from .diagnosis_matcher import DiagnosisMatcher
        _diagnosis_matcher = DiagnosisMatcher()
    return _diagnosis_matcher


def get_procedure_matcher() -> "ProcedureMatcher":
    """获取或创建手术操作匹配器实例"""
    global _procedure_matcher
    if _procedure_matcher is None:
        from .procedure_matcher import ProcedureMatcher
        _procedure_matcher = ProcedureMatcher()
    return _procedure_matcher


@app.post("/api/v1/simulate", response_model=DRGResult)
async def simulate(request: SimulateRequest) -> DRGResult:
    """单次 DRG 分组模拟

    Args:
        request: 包含主诊断、次诊断和手术操作的请求

    Returns:
        DRG 分组结果
    """
    engine = get_engine()

    # 构建主诊断、次诊断、手术参数
    main_diagnosis = {
        "code": request.main_diagnosis.code,
        "name": request.main_diagnosis.name,
    }

    secondary_diagnoses = [
        {"code": d.code, "name": d.name}
        for d in request.secondary_diagnoses
    ] if request.secondary_diagnoses else []

    procedures = [
        {"code": p.code, "name": p.name}
        for p in request.procedures
    ] if request.procedures else []

    # 执行分组
    result = engine.group(main_diagnosis, secondary_diagnoses, procedures)

    if not result.success:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=result.error_message)

    # 转换为 API 响应模型
    cc_mcc_detail = []
    for judgment in result.cc_mcc_detail or []:
        cc_mcc_detail.append(CCMCCDetail(
            diagnosis_code=judgment.code,
            diagnosis_name=judgment.name,
            level=judgment.judgment.lower() if judgment.judgment else "none",
        ))

    return DRGResult(
        code=result.drg_code or "",
        name=result.drg_name or "",
        weight=result.weight or 0.0,
        rate=result.rate or 0.0,
        estimated_income=result.estimated_income or 0.0,
        cc_mcc_detail=cc_mcc_detail,
        mdc_code=result.mdc_code,
        mdc_name=result.mdc_name,
        adrg_code=result.adrg_code,
        adrg_name=result.adrg_name,
    )


@app.post("/api/v1/compare", response_model=CompareResult)
async def compare(request: CompareRequest) -> CompareResult:
    """多诊断组合对比

    Args:
        request: 包含多个诊断组合的请求

    Returns:
        对比结果
    """
    if len(request.combinations) < 2:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="至少需要 2 个诊断组合进行对比")

    if len(request.combinations) > 5:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="最多支持 5 个诊断组合对比")

    comparator = get_comparator()

    # 转换为引擎需要的格式
    combinations = []
    for combo in request.combinations:
        combinations.append({
            "main_diagnosis": {
                "code": combo.main_diagnosis.code,
                "name": combo.main_diagnosis.name,
            },
            "secondary_diagnoses": [
                {"code": d.code, "name": d.name}
                for d in combo.secondary_diagnoses
            ] if combo.secondary_diagnoses else [],
            "procedures": [
                {"code": p.code, "name": p.name}
                for p in combo.procedures
            ] if combo.procedures else [],
        })

    # 执行对比
    compare_result = comparator.compare(combinations)

    # 转换为 API 响应模型
    results = []
    for result in compare_result.results:
        if not result.success:
            # 失败的分组返回错误信息
            results.append(DRGResult(
                code="",
                name=result.error_message or "分组失败",
                weight=0.0,
                rate=0.0,
                estimated_income=0.0,
                cc_mcc_detail=[],
            ))
            continue

        cc_mcc_detail = []
        for judgment in result.cc_mcc_detail or []:
            cc_mcc_detail.append(CCMCCDetail(
                diagnosis_code=judgment.code,
                diagnosis_name=judgment.name,
                level=judgment.judgment.lower() if judgment.judgment else "none",
            ))

        results.append(DRGResult(
            code=result.drg_code or "",
            name=result.drg_name or "",
            weight=result.weight or 0.0,
            rate=result.rate or 0.0,
            estimated_income=result.estimated_income or 0.0,
            cc_mcc_detail=cc_mcc_detail,
            mdc_code=result.mdc_code,
            mdc_name=result.mdc_name,
            adrg_code=result.adrg_code,
            adrg_name=result.adrg_name,
        ))

    # 转换差异项
    differences = [
        DifferenceItem(
            combination_id=d.get("field", ""),
            field=d.get("impact", ""),
            value=d.get("description", ""),
        )
        for d in compare_result.differences
    ]

    return CompareResult(
        results=results,
        differences=differences,
        income_diff=compare_result.income_diff or 0.0,
    )


@app.get("/api/v1/mdcs", response_model=list[MDCInfo])
async def list_mdcs() -> list[MDCInfo]:
    """获取所有 MDC 列表

    Returns:
        MDC 信息列表
    """
    from .rules_loader import RuleLoader
    rule_loader = RuleLoader()

    mdcs = rule_loader.get_all_mdcs()
    result = []
    for mdc in mdcs:
        adrgs = rule_loader.get_adrgs_for_mdc(mdc.get("code", ""))
        result.append(MDCInfo(
            code=mdc.get("code", ""),
            name=mdc.get("name", ""),
            adrg_count=len(adrgs),
        ))
    return result


@app.get("/api/v1/adrgs/{mdc_code}", response_model=list[ADRGInfo])
async def list_adrgs(mdc_code: str) -> list[ADRGInfo]:
    """获取指定 MDC 下的所有 ADRG

    Args:
        mdc_code: MDC 编码，如 "MDC01" 或 "01"

    Returns:
        ADRG 信息列表
    """
    from .rules_loader import RuleLoader

    # 规范化 MDC 编码
    if not mdc_code.upper().startswith("MDC"):
        mdc_code = f"MDC{mdc_code.zfill(2)}"

    rule_loader = RuleLoader()

    # 获取 MDC 信息用于获取名称
    mdc = rule_loader.get_mdc_by_code(mdc_code)
    if mdc is None:
        raise HTTPException(status_code=404, detail=f"MDC {mdc_code} 不存在")

    adrgs = rule_loader.get_adrgs_for_mdc(mdc_code)
    result = []
    for adrg in adrgs:
        drgs = rule_loader.get_drgs_for_adrg(adrg.get("code", ""))
        result.append(ADRGInfo(
            code=adrg.get("code", ""),
            name=adrg.get("name", ""),
            mdc_code=mdc_code,
            drg_count=len(drgs),
        ))
    return result


@app.get("/api/v1/drgs/{adrg_code}", response_model=list[DRGInfo])
async def list_drgs(adrg_code: str) -> list[DRGInfo]:
    """获取指定 ADRG 下的所有 DRG

    Args:
        adrg_code: ADRG 编码，如 "ES31"

    Returns:
        DRG 信息列表
    """
    from .rules_loader import RuleLoader

    rule_loader = RuleLoader()

    # 获取 ADRG 信息
    adrg = rule_loader.get_adrg_by_code(adrg_code)
    if adrg is None:
        raise HTTPException(status_code=404, detail=f"ADRG {adrg_code} 不存在")

    drgs = rule_loader.get_drgs_for_adrg(adrg_code)
    result = []
    for drg in drgs:
        cc_list = drg.get("cc_list", [])
        mcc_list = drg.get("mcc_list", [])
        result.append(DRGInfo(
            code=drg.get("code", ""),
            name=drg.get("name", ""),
            adrg_code=adrg_code,
            weight=drg.get("weight", 0.0),
            has_mcc=len(mcc_list) > 0,
            has_cc=len(cc_list) > 0,
        ))
    return result


@app.get("/api/v1/diagnoses/search", response_model=list[DiagnosisSearchResult])
async def search_diagnoses(q: str = "", limit: int = 10) -> list[DiagnosisSearchResult]:
    """诊断模糊搜索

    Args:
        q: 搜索关键词（编码或名称）
        limit: 返回结果数量限制，默认 10

    Returns:
        匹配的诊断列表
    """
    from .rules_loader import RuleLoader

    if not q or not q.strip():
        return []

    matcher = get_diagnosis_matcher()
    suggestions = matcher.get_diagnosis_suggestions(q.strip(), limit)

    rule_loader = RuleLoader()
    result = []
    for diag in suggestions:
        mdc_code = diag.get("mdc_code", "")
        adrg_code = diag.get("adrg_code", "")

        # 获取 MDC 和 ADRG 名称
        mdc = rule_loader.get_mdc_by_code(mdc_code)
        adrg = rule_loader.get_adrg_by_code(adrg_code)

        result.append(DiagnosisSearchResult(
            code=diag.get("code", ""),
            name=diag.get("name", ""),
            mdc_code=mdc_code,
            mdc_name=mdc.get("name", "") if mdc else "",
            adrg_code=adrg_code,
            adrg_name=adrg.get("name", "") if adrg else "",
        ))
    return result


@app.get("/api/v1/procedures/search", response_model=list[ProcedureSearchResult])
async def search_procedures(q: str = "", limit: int = 10) -> list[ProcedureSearchResult]:
    """手术操作模糊搜索

    Args:
        q: 搜索关键词（编码或名称）
        limit: 返回结果数量限制，默认 10

    Returns:
        匹配的手术操作列表
    """
    if not q or not q.strip():
        return []

    matcher = get_procedure_matcher()
    suggestions = matcher.get_procedure_suggestions(q.strip(), limit)

    result = []
    for proc in suggestions:
        result.append(ProcedureSearchResult(
            code=proc.get("code", ""),
            name=proc.get("name", ""),
            adrg_codes=proc.get("adrg_codes", []),
        ))
    return result

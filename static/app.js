/**
 * DRG诊断选择实时分组模拟器 - 前端JavaScript
 */

// ============ 状态管理 ============

// 主诊断
let mainDiagnosis = null;

// 次诊断列表
let secondaryDiagnoses = [];

// 手术操作列表
let procedures = [];

// 对比模式
let compareMode = false;

// 诊断组合列表（对比模式）
let combinations = [];

// ============ DOM 元素缓存 ============

const elements = {
    // 主诊断
    mainDiagnosisInput: document.getElementById('mainDiagnosis'),
    mainDiagnosisDropdown: document.getElementById('mainDiagnosisDropdown'),
    mainDiagnosisSelected: document.getElementById('mainDiagnosisSelected'),

    // 次诊断
    secondaryDiagnosisInput: document.getElementById('secondaryDiagnosis'),
    secondaryDiagnosisDropdown: document.getElementById('secondaryDiagnosisDropdown'),
    secondaryDiagnosisList: document.getElementById('secondaryDiagnosisList'),

    // 手术操作
    procedureInput: document.getElementById('procedureInput'),
    procedureDropdown: document.getElementById('procedureDropdown'),
    procedureList: document.getElementById('procedureList'),

    // 按钮
    simulateBtn: document.getElementById('simulateBtn'),
    compareBtn: document.getElementById('compareBtn'),

    // 模式切换
    compareMode: document.getElementById('compareMode'),
    comparePanel: document.getElementById('comparePanel'),
    combinationList: document.getElementById('combinationList'),

    // 结果区域
    singleResult: document.getElementById('singleResult'),
    compareResult: document.getElementById('compareResult'),
    loading: document.getElementById('loading'),
    errorMessage: document.getElementById('errorMessage'),
    initialHint: document.getElementById('initialHint'),

    // 结果详情
    drgCode: document.getElementById('drgCode'),
    drgName: document.getElementById('drgName'),
    mdcInfo: document.getElementById('mdcInfo'),
    adrgInfo: document.getElementById('adrgInfo'),
    drgWeight: document.getElementById('drgWeight'),
    drgRate: document.getElementById('drgRate'),
    estimatedIncome: document.getElementById('estimatedIncome'),
    ccMccDetails: document.getElementById('ccMccDetails'),
    ccMccTableBody: document.getElementById('ccMccTableBody'),

    // 对比结果
    incomeDiff: document.getElementById('incomeDiff'),
    compareTable: document.getElementById('compareTable'),
};

// ============ 工具函数 ============

/**
 * 延迟执行（防抖）
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * 显示下拉菜单
 */
function showDropdown(dropdown, items, renderItem) {
    if (!items || items.length === 0) {
        dropdown.classList.add('hidden');
        return;
    }

    dropdown.innerHTML = items.map(renderItem).join('');
    dropdown.classList.remove('hidden');
}

/**
 * 隐藏下拉菜单
 */
function hideDropdown(dropdown) {
    dropdown.classList.add('hidden');
}

/**
 * 显示加载状态
 */
function showLoading() {
    elements.loading.classList.remove('hidden');
    elements.singleResult.classList.add('hidden');
    elements.compareResult.classList.add('hidden');
    elements.errorMessage.classList.add('hidden');
    elements.initialHint.classList.add('hidden');
}

/**
 * 隐藏加载状态
 */
function hideLoading() {
    elements.loading.classList.add('hidden');
}

/**
 * 显示错误信息
 */
function showError(message) {
    elements.errorMessage.textContent = message;
    elements.errorMessage.classList.remove('hidden');
    elements.loading.classList.add('hidden');
    elements.singleResult.classList.add('hidden');
    elements.compareResult.classList.add('hidden');
    elements.initialHint.classList.add('hidden');
}

/**
 * 格式化金额
 */
function formatCurrency(amount) {
    return `¥${parseFloat(amount).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

// ============ 主诊断相关 ============

/**
 * 搜索主诊断
 */
const searchMainDiagnosis = debounce(async (query) => {
    if (!query || query.length < 1) {
        hideDropdown(elements.mainDiagnosisDropdown);
        return;
    }

    try {
        const response = await fetch(`/api/v1/diagnoses/search?q=${encodeURIComponent(query)}&limit=10`);
        if (!response.ok) throw new Error('搜索失败');

        const diagnoses = await response.json();
        showDropdown(elements.mainDiagnosisDropdown, diagnoses, (diag) => `
            <div class="dropdown-item" onclick="selectMainDiagnosis('${diag.code}', '${diag.name}')">
                <span class="code">${diag.code}</span>
                <span class="name">${diag.name}</span>
            </div>
        `);
    } catch (error) {
        console.error('搜索主诊断失败:', error);
        hideDropdown(elements.mainDiagnosisDropdown);
    }
}, 300);

/**
 * 选择主诊断
 */
function selectMainDiagnosis(code, name) {
    mainDiagnosis = { code, name };

    // 显示已选择的项目
    elements.mainDiagnosisSelected.classList.remove('hidden');
    elements.mainDiagnosisSelected.querySelector('.selected-code').textContent = code;
    elements.mainDiagnosisSelected.querySelector('.selected-name').textContent = name;

    // 隐藏输入框和下拉菜单
    elements.mainDiagnosisInput.classList.add('hidden');
    hideDropdown(elements.mainDiagnosisDropdown);

    // 清空输入
    elements.mainDiagnosisInput.value = '';
}

/**
 * 移除主诊断
 */
function removeMainDiagnosis() {
    mainDiagnosis = null;
    elements.mainDiagnosisSelected.classList.add('hidden');
    elements.mainDiagnosisInput.classList.remove('hidden');
    elements.mainDiagnosisInput.focus();
}

// ============ 次诊断相关 ============

/**
 * 搜索次诊断
 */
const searchSecondaryDiagnosis = debounce(async (query) => {
    if (!query || query.length < 1) {
        hideDropdown(elements.secondaryDiagnosisDropdown);
        return;
    }

    // 排除已选择的次诊断
    const selectedCodes = secondaryDiagnoses.map(d => d.code);

    try {
        const response = await fetch(`/api/v1/diagnoses/search?q=${encodeURIComponent(query)}&limit=10`);
        if (!response.ok) throw new Error('搜索失败');

        let diagnoses = await response.json();

        // 过滤掉已选择的
        diagnoses = diagnoses.filter(d => !selectedCodes.includes(d.code));

        showDropdown(elements.secondaryDiagnosisDropdown, diagnoses, (diag) => `
            <div class="dropdown-item" onclick="addSecondaryDiagnosis('${diag.code}', '${diag.name}')">
                <span class="code">${diag.code}</span>
                <span class="name">${diag.name}</span>
            </div>
        `);
    } catch (error) {
        console.error('搜索次诊断失败:', error);
        hideDropdown(elements.secondaryDiagnosisDropdown);
    }
}, 300);

/**
 * 添加次诊断
 */
function addSecondaryDiagnosis(code, name) {
    // 防止重复添加
    if (secondaryDiagnoses.some(d => d.code === code)) {
        return;
    }

    secondaryDiagnoses.push({ code, name });
    renderSecondaryDiagnoses();
    elements.secondaryDiagnosisInput.value = '';
    hideDropdown(elements.secondaryDiagnosisDropdown);
}

/**
 * 移除次诊断
 */
function removeSecondaryDiagnosis(code) {
    secondaryDiagnoses = secondaryDiagnoses.filter(d => d.code !== code);
    renderSecondaryDiagnoses();
}

/**
 * 渲染次诊断列表
 */
function renderSecondaryDiagnoses() {
    elements.secondaryDiagnosisList.innerHTML = secondaryDiagnoses.map(d => `
        <span class="tag">
            <span class="tag-code">${d.code}</span>
            <span class="tag-name">${d.name}</span>
            <button type="button" class="tag-remove" onclick="removeSecondaryDiagnosis('${d.code}')">×</button>
        </span>
    `).join('');
}

// ============ 手术操作相关 ============

/**
 * 搜索手术操作
 */
const searchProcedure = debounce(async (query) => {
    if (!query || query.length < 1) {
        hideDropdown(elements.procedureDropdown);
        return;
    }

    // 排除已选择的手术
    const selectedCodes = procedures.map(p => p.code);

    try {
        const response = await fetch(`/api/v1/procedures/search?q=${encodeURIComponent(query)}&limit=10`);
        if (!response.ok) throw new Error('搜索失败');

        let proceduresList = await response.json();

        // 过滤掉已选择的
        proceduresList = proceduresList.filter(p => !selectedCodes.includes(p.code));

        showDropdown(elements.procedureDropdown, proceduresList, (proc) => `
            <div class="dropdown-item" onclick="addProcedure('${proc.code}', '${proc.name}')">
                <span class="code">${proc.code}</span>
                <span class="name">${proc.name}</span>
            </div>
        `);
    } catch (error) {
        console.error('搜索手术操作失败:', error);
        hideDropdown(elements.procedureDropdown);
    }
}, 300);

/**
 * 添加手术操作
 */
function addProcedure(code, name) {
    // 防止重复添加
    if (procedures.some(p => p.code === code)) {
        return;
    }

    procedures.push({ code, name });
    renderProcedures();
    elements.procedureInput.value = '';
    hideDropdown(elements.procedureDropdown);
}

/**
 * 移除手术操作
 */
function removeProcedure(code) {
    procedures = procedures.filter(p => p.code !== code);
    renderProcedures();
}

/**
 * 渲染手术操作列表
 */
function renderProcedures() {
    elements.procedureList.innerHTML = procedures.map(p => `
        <span class="tag">
            <span class="tag-code">${p.code}</span>
            <span class="tag-name">${p.name}</span>
            <button type="button" class="tag-remove" onclick="removeProcedure('${p.code}')">×</button>
        </span>
    `).join('');
}

// ============ 分组模拟 ============

/**
 * 执行 DRG 分组模拟
 */
async function simulate() {
    // 验证主诊断
    if (!mainDiagnosis) {
        showError('请选择主诊断');
        return;
    }

    showLoading();

    try {
        const request = {
            main_diagnosis: {
                code: mainDiagnosis.code,
                name: mainDiagnosis.name,
            },
            secondary_diagnoses: secondaryDiagnoses.map(d => ({
                code: d.code,
                name: d.name,
            })),
            procedures: procedures.map(p => ({
                code: p.code,
                name: p.name,
            })),
        };

        const response = await fetch('/api/v1/simulate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '分组失败');
        }

        const result = await response.json();
        displayResult(result);

    } catch (error) {
        showError(error.message || '分组模拟失败，请稍后重试');
    }
}

/**
 * 显示分组结果
 */
function displayResult(result) {
    hideLoading();
    elements.errorMessage.classList.add('hidden');
    elements.initialHint.classList.add('hidden');
    elements.compareResult.classList.add('hidden');
    elements.singleResult.classList.remove('hidden');

    // 填充结果数据
    elements.drgCode.textContent = result.code || '--';
    elements.drgName.textContent = result.name || '--';
    elements.mdcInfo.textContent = result.mdc_code ? `${result.mdc_code} ${result.mdc_name || ''}` : '--';
    elements.adrgInfo.textContent = result.adrg_code ? `${result.adrg_code} ${result.adrg_name || ''}` : '--';
    elements.drgWeight.textContent = result.weight || '0.00';
    elements.drgRate.textContent = formatCurrency(result.rate || 0);
    elements.estimatedIncome.textContent = formatCurrency(result.estimated_income || 0);

    // 显示 CC/MCC 详情
    if (result.cc_mcc_detail && result.cc_mcc_detail.length > 0) {
        elements.ccMccDetails.classList.remove('hidden');
        elements.ccMccTableBody.innerHTML = result.cc_mcc_detail.map(item => `
            <tr>
                <td>${item.diagnosis_code}</td>
                <td>${item.diagnosis_name}</td>
                <td><span class="level-badge ${item.level}">${getLevelText(item.level)}</span></td>
            </tr>
        `).join('');
    } else {
        elements.ccMccDetails.classList.add('hidden');
    }
}

/**
 * 获取 CC/MCC 级别文字
 */
function getLevelText(level) {
    const levelMap = {
        'mcc': 'MCC（主要并发症）',
        'cc': 'CC（并发症）',
        'none': '无并发症',
    };
    return levelMap[level] || level;
}

/**
 * 清空所有输入
 */
function clearAll() {
    mainDiagnosis = null;
    secondaryDiagnoses = [];
    procedures = [];
    combinations = [];

    // 重置主诊断
    elements.mainDiagnosisSelected.classList.add('hidden');
    elements.mainDiagnosisInput.classList.remove('hidden');
    elements.mainDiagnosisInput.value = '';

    // 重置次诊断
    elements.secondaryDiagnosisInput.value = '';
    renderSecondaryDiagnoses();

    // 重置手术操作
    elements.procedureInput.value = '';
    renderProcedures();

    // 隐藏对比面板
    compareMode = false;
    elements.compareMode.checked = false;
    elements.comparePanel.classList.add('hidden');
    elements.compareBtn.classList.add('hidden');

    // 隐藏结果
    elements.singleResult.classList.add('hidden');
    elements.compareResult.classList.add('hidden');
    elements.errorMessage.classList.add('hidden');
    elements.initialHint.classList.remove('hidden');
}

// ============ 对比模式 ============

/**
 * 切换对比模式
 */
function toggleCompareMode() {
    compareMode = elements.compareMode.checked;
    elements.comparePanel.classList.toggle('hidden', !compareMode);

    if (compareMode) {
        elements.compareBtn.classList.remove('hidden');
    } else {
        elements.compareBtn.classList.add('hidden');
        combinations = [];
        renderCombinations();
    }
}

/**
 * 添加当前组合到对比列表
 */
function addCombination() {
    if (!mainDiagnosis) {
        showError('请先选择主诊断');
        return;
    }

    const combo = {
        id: `combo_${Date.now()}`,
        main_diagnosis: mainDiagnosis,
        secondary_diagnoses: [...secondaryDiagnoses],
        procedures: [...procedures],
    };

    combinations.push(combo);
    renderCombinations();

    // 重置当前输入
    clearAll();
}

/**
 * 移除组合
 */
function removeCombination(id) {
    combinations = combinations.filter(c => c.id !== id);
    renderCombinations();
}

/**
 * 渲染组合列表
 */
function renderCombinations() {
    elements.combinationList.innerHTML = combinations.map((combo, index) => {
        const mainText = `${combo.main_diagnosis.code} ${combo.main_diagnosis.name}`;
        const secondaryText = combo.secondary_diagnoses.length > 0
            ? ` + ${combo.secondary_diagnoses.map(d => d.code).join(', ')}`
            : '';
        const procedureText = combo.procedures.length > 0
            ? ` + [${combo.procedures.map(p => p.code).join(', ')}]`
            : '';

        return `
            <div class="combination-item">
                <span class="combo-id">组合${index + 1}</span>
                <span class="combo-text">${mainText}${secondaryText}${procedureText}</span>
                <button type="button" class="combo-remove" onclick="removeCombination('${combo.id}')">×</button>
            </div>
        `;
    }).join('');

    // 更新对比按钮状态
    elements.compareBtn.classList.toggle('hidden', combinations.length < 2);
}

/**
 * 执行对比
 */
async function runCompare() {
    if (combinations.length < 2) {
        showError('请至少添加2个诊断组合进行对比');
        return;
    }

    showLoading();

    try {
        const request = {
            combinations: combinations.map((combo, index) => ({
                id: combo.id,
                main_diagnosis: {
                    code: combo.main_diagnosis.code,
                    name: combo.main_diagnosis.name,
                },
                secondary_diagnoses: combo.secondary_diagnoses.map(d => ({
                    code: d.code,
                    name: d.name,
                })),
                procedures: combo.procedures.map(p => ({
                    code: p.code,
                    name: p.name,
                })),
            })),
        };

        const response = await fetch('/api/v1/compare', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '对比失败');
        }

        const result = await response.json();
        displayCompareResult(result);

    } catch (error) {
        showError(error.message || '对比失败，请稍后重试');
    }
}

/**
 * 显示对比结果
 */
function displayCompareResult(result) {
    hideLoading();
    elements.errorMessage.classList.add('hidden');
    elements.initialHint.classList.add('hidden');
    elements.singleResult.classList.add('hidden');
    elements.compareResult.classList.remove('hidden');

    // 显示收入差距
    elements.incomeDiff.textContent = formatCurrency(result.income_diff || 0);

    // 生成对比表格
    let tableHtml = `
        <table class="compare-table">
            <thead>
                <tr>
                    <th>组合</th>
                    <th>DRG编码</th>
                    <th>DRG名称</th>
                    <th>MDC</th>
                    <th>ADRG</th>
                    <th>权重</th>
                    <th>预估收入</th>
                </tr>
            </thead>
            <tbody>
    `;

    result.results.forEach((r, index) => {
        const hasDiff = result.differences && result.differences.some(d => d.combination_id === combinations[index].id);
        tableHtml += `
            <tr>
                <td>组合${index + 1}</td>
                <td>${r.code || '--'}</td>
                <td>${r.name || '--'}</td>
                <td>${r.mdc_code || '--'}</td>
                <td>${r.adrg_code || '--'}</td>
                <td>${r.weight || '0.00'}</td>
                <td>${formatCurrency(r.estimated_income || 0)}</td>
            </tr>
        `;
    });

    tableHtml += `
            </tbody>
        </table>
    `;

    elements.compareTable.innerHTML = tableHtml;
}

// ============ 事件监听 ============

// 主诊断输入
elements.mainDiagnosisInput.addEventListener('input', (e) => {
    searchMainDiagnosis(e.target.value);
});

elements.mainDiagnosisInput.addEventListener('focus', (e) => {
    if (e.target.value.length >= 1) {
        searchMainDiagnosis(e.target.value);
    }
});

// 次诊断输入
elements.secondaryDiagnosisInput.addEventListener('input', (e) => {
    searchSecondaryDiagnosis(e.target.value);
});

elements.secondaryDiagnosisInput.addEventListener('focus', (e) => {
    if (e.target.value.length >= 1) {
        searchSecondaryDiagnosis(e.target.value);
    }
});

// 手术操作输入
elements.procedureInput.addEventListener('input', (e) => {
    searchProcedure(e.target.value);
});

elements.procedureInput.addEventListener('focus', (e) => {
    if (e.target.value.length >= 1) {
        searchProcedure(e.target.value);
    }
});

// 点击其他地方关闭下拉菜单
document.addEventListener('click', (e) => {
    // 主诊断下拉
    if (!e.target.closest('#mainDiagnosis') && !e.target.closest('#mainDiagnosisDropdown')) {
        hideDropdown(elements.mainDiagnosisDropdown);
    }

    // 次诊断下拉
    if (!e.target.closest('#secondaryDiagnosis') && !e.target.closest('#secondaryDiagnosisDropdown')) {
        hideDropdown(elements.secondaryDiagnosisDropdown);
    }

    // 手术操作下拉
    if (!e.target.closest('#procedureInput') && !e.target.closest('#procedureDropdown')) {
        hideDropdown(elements.procedureDropdown);
    }
});

// 对比模式切换
elements.compareMode.addEventListener('change', toggleCompareMode);

// 键盘事件处理
document.addEventListener('keydown', (e) => {
    // Enter 键触发表单提交（如果不是在搜索下拉中）
    if (e.key === 'Enter') {
        const activeDropdown = document.querySelector('.dropdown:not(.hidden)');
        if (!activeDropdown) {
            // 如果有主诊断则执行模拟
            if (mainDiagnosis) {
                simulate();
            }
        }
    }

    // Escape 键关闭下拉菜单
    if (e.key === 'Escape') {
        hideDropdown(elements.mainDiagnosisDropdown);
        hideDropdown(elements.secondaryDiagnosisDropdown);
        hideDropdown(elements.procedureDropdown);
    }
});

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    // 确保初始状态正确
    elements.comparePanel.classList.add('hidden');
    elements.compareBtn.classList.add('hidden');
});
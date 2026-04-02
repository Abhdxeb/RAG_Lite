// 全局变量
const API_BASE_URL = window.location.origin;
let pendingFiles = []; // 待上传的文件列表（File 对象）
let isUploading = false;
let isVectorizing = false;
let isSavingPrompt = false;

// DOM 元素
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const selectFileBtn = document.getElementById('selectFileBtn');
const pendingFileListDiv = document.getElementById('pendingFileList');
const rawDataFileListDiv = document.getElementById('rawDataFileList');
const deletedDataFileListDiv = document.getElementById('deletedDataFileList');
const failedDataFileListDiv = document.getElementById('failedDataFileList');
const uploadFilesBtn = document.getElementById('uploadFilesBtn');
const updateKnowledgeBtn = document.getElementById('updateKnowledgeBtn');
const refreshRawDataBtn = document.getElementById('refreshRawDataBtn');
const refreshDeletedDataBtn = document.getElementById('refreshDeletedDataBtn');
const refreshFailedDataBtn = document.getElementById('refreshFailedDataBtn');
const clearDeletedDataBtn = document.getElementById('clearDeletedDataBtn');
const clearFailedDataBtn = document.getElementById('clearFailedDataBtn');
const collectionNameInput = document.getElementById('collectionName');
const promptTextarea = document.getElementById('promptText');
const savePromptBtn = document.getElementById('savePromptBtn');
const toastContainer = document.getElementById('toastContainer');
const temperatureRange = document.getElementById('temperatureRange');
const temperatureInput = document.getElementById('temperatureInput');
const temperatureValue = document.getElementById('temperatureValue');
const seedRandomCheckbox = document.getElementById('seedRandomCheckbox');
const seedInputWrapper = document.getElementById('seedInputWrapper');
const seedInput = document.getElementById('seedInput');
const saveParamsBtn = document.getElementById('saveParamsBtn');
const currentCollectionDisplay = document.getElementById('currentCollectionDisplay');
const toggleCollectionListBtn = document.getElementById('toggleCollectionListBtn');
const collectionDropdown = document.getElementById('collectionDropdown');
const closeCollectionDropdown = document.getElementById('closeCollectionDropdown');
const collectionList = document.getElementById('collectionList');
const knowledgePromptText = document.getElementById('knowledgePromptText');
const saveKnowledgePromptBtn = document.getElementById('saveKnowledgePromptBtn');

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    loadAllFileLists();
    loadAgentPrompt();
    loadAgentParams();
    loadCurrentCollection();
    loadKnowledgePrompt();
    setupEventListeners();
});

// 加载所有文件列表
// 加载所有文件列表（等待全部完成）
async function loadAllFileLists() {
    await Promise.all([
        loadRawDataFiles(),
        loadDeletedDataFiles(),
        loadFailedDataFiles()
    ]);
}

// 事件监听设置
function setupEventListeners() {
    // 拖拽事件
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });
    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        const files = Array.from(e.dataTransfer.files);
        handleFilesSelected(files);
    });

    // 点击选择文件
    //selectFileBtn.addEventListener('click', () => {
    //    fileInput.click();
    //});
    fileInput.addEventListener('change', (e) => {
        handleFilesSelected(Array.from(e.target.files));
        fileInput.value = ''; // 允许再次选择相同文件
    });

    // 上传按钮
    uploadFilesBtn.addEventListener('click', uploadPendingFiles);

    // 刷新各列表
    refreshRawDataBtn.addEventListener('click', loadRawDataFiles);
    refreshDeletedDataBtn.addEventListener('click', loadDeletedDataFiles);
    refreshFailedDataBtn.addEventListener('click', loadFailedDataFiles);

    // 清空操作
    clearDeletedDataBtn.addEventListener('click', () => clearFileList('deleted'));
    clearFailedDataBtn.addEventListener('click', () => clearFileList('failed'));

    // 更新知识库
    updateKnowledgeBtn.addEventListener('click', triggerVectorization);

    // 保存提示词
    savePromptBtn.addEventListener('click', savePrompt);

    // 保存参数按钮
    saveParamsBtn.addEventListener('click', saveAgentParams);

    // 温度同步
    temperatureRange.addEventListener('input', (e) => {
        const val = parseFloat(e.target.value);
        syncTemperature(val);
    });
    temperatureInput.addEventListener('input', (e) => {
        let val = parseFloat(e.target.value);
        if (isNaN(val)) val = 0;
        val = Math.min(2, Math.max(0, val));
        syncTemperature(val);
    });

    // 种子复选框控制
    seedRandomCheckbox.addEventListener('change', function() {
        if (this.checked) {
            seedInputWrapper.classList.add('disabled');
            seedInput.disabled = true;
        } else {
            seedInputWrapper.classList.remove('disabled');
            seedInput.disabled = false;
        }
    });

    // 集合下拉菜单
    toggleCollectionListBtn.addEventListener('click', toggleCollectionDropdown);
    closeCollectionDropdown.addEventListener('click', hideCollectionDropdown);
    document.addEventListener('click', (e) => {
        if (!collectionDropdown.contains(e.target) && e.target !== toggleCollectionListBtn && !toggleCollectionListBtn.contains(e.target)) {
            hideCollectionDropdown();
        }
    });

    // 保存知识库提示词
    saveKnowledgePromptBtn.addEventListener('click', saveKnowledgePrompt);
}

// 处理选择的文件
function handleFilesSelected(files) {
    const MAX_SIZE = 100 * 1024 * 1024; // 100MB
    const validFiles = files.filter(f => f.size <= MAX_SIZE);
    const oversized = files.filter(f => f.size > MAX_SIZE);
    if (oversized.length > 0) {
        showToast(`以下文件超过100MB限制，已忽略：${oversized.map(f => f.name).join(', ')}`, 'error');
    }

    if (validFiles.length === 0) return;

    // 确保待上传文件列表容器可见
    pendingFileListDiv.classList.remove('hidden');

    validFiles.forEach(newFile => {
        const exists = pendingFiles.some(f => f.name === newFile.name && f.size === newFile.size);
        if (!exists) {
            pendingFiles.push(newFile);
        }
    });

    updatePendingFileList();
    uploadFilesBtn.disabled = pendingFiles.length === 0;
}

// 更新待上传文件列表UI
function updatePendingFileList() {
    if (pendingFiles.length === 0) {
        pendingFileListDiv.classList.add('hidden');
        return;
    }
    pendingFileListDiv.classList.remove('hidden');
    pendingFileListDiv.innerHTML = '';
    pendingFiles.forEach((file, index) => {
        const item = document.createElement('div');
        item.className = 'file-item';
        item.innerHTML = `
            <div>
                <i class="fas fa-file"></i>
                <span>${file.name} (${(file.size / 1024).toFixed(1)} KB)</span>
            </div>
            <i class="fas fa-times remove-file" data-index="${index}"></i>
        `;
        item.querySelector('.remove-file').addEventListener('click', (e) => {
            e.stopPropagation();
            const idx = parseInt(e.target.dataset.index);
            pendingFiles.splice(idx, 1);
            updatePendingFileList();
            uploadFilesBtn.disabled = pendingFiles.length === 0;
        });
        pendingFileListDiv.appendChild(item);
    });
}

// 上传待处理文件
async function uploadPendingFiles() {
    if (pendingFiles.length === 0 || isUploading) return;

    isUploading = true;
    uploadFilesBtn.disabled = true;
    uploadFilesBtn.innerHTML = '<span class="loading-spinner"></span> 上传中...';

    const formData = new FormData();
    pendingFiles.forEach(file => {
        formData.append('files', file);
    });

    try {
        const response = await fetch(`${API_BASE_URL}/upload_files`, {
            method: 'POST',
            body: formData
        });
        const result = await response.json();

        if (response.ok) {
            showToast(`成功上传 ${result.saved_files.length} 个文件`, 'success');
            if (result.errors && result.errors.length > 0) {
                console.warn('部分文件上传失败:', result.errors);
                showToast(`部分文件上传失败: ${result.errors.map(e => e.file).join(', ')}`, 'error');
            }
            pendingFiles = [];
            updatePendingFileList();
            await loadAllFileLists(); // 刷新已上传列表
        } else {
            showToast(`上传失败: ${result.detail || '未知错误'}`, 'error');
        }
    } catch (error) {
        console.error('上传出错:', error);
        showToast('网络错误，上传失败', 'error');
    } finally {
        isUploading = false;
        uploadFilesBtn.disabled = pendingFiles.length === 0;
        uploadFilesBtn.innerHTML = '上传文件';
    }
}

// 加载 /raw_data 文件列表
async function loadRawDataFiles() {
    rawDataFileListDiv.innerHTML = '<div class="file-item empty-item"><span class="loading-spinner"></span> 加载中...</div>';
    try {
        const response = await fetch(`${API_BASE_URL}/raw_data`);
        const data = await response.json();
        if (response.ok && Array.isArray(data)) {
            renderFileList(rawDataFileListDiv, data, '暂无已上传文件');
        } else {
            rawDataFileListDiv.innerHTML = '<div class="file-item empty-item">加载失败</div>';
        }
    } catch (error) {
        console.error('加载 raw_data 失败:', error);
        rawDataFileListDiv.innerHTML = '<div class="file-item empty-item">加载失败，请重试</div>';
    }
}

// 加载 /deleted_data 文件列表
async function loadDeletedDataFiles() {
    deletedDataFileListDiv.innerHTML = '<div class="file-item empty-item"><span class="loading-spinner"></span> 加载中...</div>';
    try {
        const response = await fetch(`${API_BASE_URL}/deleted_data`);
        const data = await response.json();
        if (response.ok && Array.isArray(data)) {
            renderFileList(deletedDataFileListDiv, data, '暂无已处理文件');
        } else {
            deletedDataFileListDiv.innerHTML = '<div class="file-item empty-item">加载失败</div>';
        }
    } catch (error) {
        console.error('加载 deleted_data 失败:', error);
        deletedDataFileListDiv.innerHTML = '<div class="file-item empty-item">加载失败，请重试</div>';
    }
}

// 加载 /failed_data 文件列表
async function loadFailedDataFiles() {
    failedDataFileListDiv.innerHTML = '<div class="file-item empty-item"><span class="loading-spinner"></span> 加载中...</div>';
    try {
        const response = await fetch(`${API_BASE_URL}/failed_data`);
        const data = await response.json();
        if (response.ok && Array.isArray(data)) {
            renderFileList(failedDataFileListDiv, data, '暂无处理失败文件');
        } else {
            failedDataFileListDiv.innerHTML = '<div class="file-item empty-item">加载失败</div>';
        }
    } catch (error) {
        console.error('加载 failed_data 失败:', error);
        failedDataFileListDiv.innerHTML = '<div class="file-item empty-item">加载失败，请重试</div>';
    }
}

// 通用渲染文件列表
function renderFileList(container, files, emptyMessage) {
    if (files.length === 0) {
        container.innerHTML = `<div class="file-item empty-item">${emptyMessage}</div>`;
        return;
    }
    container.innerHTML = '';
    files.forEach(filename => {
        const item = document.createElement('div');
        item.className = 'file-item';
        item.innerHTML = `
            <div>
                <i class="fas fa-file"></i>
                <span>${filename}</span>
            </div>
        `;
        container.appendChild(item);
    });
}

// 清空指定类型的文件列表
async function clearFileList(type) {
    const typeNames = { deleted: '已处理', failed: '处理失败' };
    if (!confirm(`确定要清空所有${typeNames[type]}文件吗？此操作不可撤销。`)) return;

    const url = type === 'deleted' ? '/deleted_data/clear' : '/failed_data/clear';
    try {
        const response = await fetch(`${API_BASE_URL}${url}`, { method: 'DELETE' });
        const result = await response.text(); // 后端返回字符串
        if (response.ok) {
            showToast(`已清空${typeNames[type]}文件`, 'success');
            // 刷新对应列表
            if (type === 'deleted') loadDeletedDataFiles();
            else loadFailedDataFiles();
        } else {
            showToast(`清空失败: ${result}`, 'error');
        }
    } catch (error) {
        console.error(`清空${type}文件失败:`, error);
        showToast('网络错误，清空失败', 'error');
    }
}

// 触发向量化
async function triggerVectorization() {
    if (isVectorizing) return;
    isVectorizing = true;
    updateKnowledgeBtn.disabled = true;
    updateKnowledgeBtn.innerHTML = '<span class="loading-spinner"></span> 处理中...';

    const collectionName = collectionNameInput.value.trim() || null;
    let url = `${API_BASE_URL}/upload_vectors`;
    if (collectionName) {
        url += `?specified_collection_name=${encodeURIComponent(collectionName)}`;
    }

    try {
        const response = await fetch(url, { method: 'POST' });
        const result = await response.json();
        if (response.ok) {
            showToast('知识库更新成功', 'success');
        } else {
            showToast(`更新失败: ${result.detail || '未知错误'}`, 'error');
        }
    } catch (error) {
        console.error('向量化失败:', error);
        showToast('网络错误，更新失败', 'error');
    } finally {
        isVectorizing = false;
        updateKnowledgeBtn.disabled = false;
        updateKnowledgeBtn.innerHTML = '更新知识库';
        // 刷新所有文件列表
        await loadAllFileLists();
    }
}

// 加载当前提示词
async function loadAgentPrompt() {
    promptTextarea.value = '加载中...';
    try {
        const response = await fetch(`${API_BASE_URL}/agent_prompt`);
        if (response.ok) {
            const text = await response.json(); // 解析 JSON，得到纯净字符串
            promptTextarea.value = text;
        } else {
            promptTextarea.value = '加载失败，请重试';
        }
    } catch (error) {
        console.error('加载提示词失败:', error);
        promptTextarea.value = '网络错误，加载失败';
    }
}

// 保存提示词
async function savePrompt() {
    if (isSavingPrompt) return;
    const newPrompt = promptTextarea.value.trim();
    if (!newPrompt) {
        showToast('提示词不能为空', 'error');
        return;
    }

    isSavingPrompt = true;
    savePromptBtn.disabled = true;
    savePromptBtn.innerHTML = '<span class="loading-spinner"></span> 保存中...';

    try {
        const saveResponse = await fetch(`${API_BASE_URL}/agent_prompt/${encodeURIComponent(newPrompt)}`, {
            method: 'POST'
        });
        const saveResult = await saveResponse.text();

        if (saveResponse.ok) {
            showToast('提示词保存成功', 'success');
            await reinitAgent();
        } else {
            showToast(`保存失败: ${saveResult}`, 'error');
        }
    } catch (error) {
        console.error('保存提示词失败:', error);
        showToast('网络错误，保存失败', 'error');
    } finally {
        isSavingPrompt = false;
        savePromptBtn.disabled = false;
        savePromptBtn.innerHTML = '保存提示词';
    }
}

// 重新初始化agent
async function reinitAgent() {
    try {
        await fetch(`${API_BASE_URL}/init_agent`);
        console.log('Agent 已重新初始化');
    } catch (error) {
        console.error('重新初始化agent失败:', error);
        showToast('Agent 重新初始化失败', 'error');
    }
}

// 显示toast提示
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        <span>${message}</span>
    `;
    toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 4000);
}

// 同步 temperature 滑动条和数字输入框
function syncTemperature(value) {
    temperatureRange.value = value;
    temperatureInput.value = value;
    temperatureValue.textContent = value;
}

// 加载当前参数
async function loadAgentParams() {
    try {
        const response = await fetch(`${API_BASE_URL}/agent_param`);
        if (response.ok) {
            const data = await response.json(); // 预期 { temperature: number, seed: number|null }
            // 设置 temperature
            if (data.temperature !== undefined) {
                syncTemperature(data.temperature);
            }
            // 设置 seed
            if (data.seed === null || data.seed === -1) {
                seedRandomCheckbox.checked = true;
                seedInput.disabled = true;
                seedInputWrapper.classList.add('disabled');
                seedInput.value = ''; // 清空输入框
            } else {
                seedRandomCheckbox.checked = false;
                seedInput.disabled = false;
                seedInputWrapper.classList.remove('disabled');
                seedInput.value = data.seed;
            }
        } else {
            showToast('加载参数失败', 'error');
        }
    } catch (error) {
        console.error('加载参数失败:', error);
        showToast('网络错误，加载参数失败', 'error');
    }
}

// 保存参数
async function saveAgentParams() {
    const temperature = parseFloat(temperatureInput.value);
    let seed = null;
    if (seedRandomCheckbox.checked) {
        seed = -1;  // 随机种子
    } else {
        const seedVal = parseInt(seedInput.value, 10);
        if (isNaN(seedVal) || seedInput.value.trim() === '') {
            showToast('请输入有效的整数种子', 'error');
            return;
        }
        seed = seedVal;
    }

    const payload = {
        temperature: temperature,
        seed: seed
    };

    saveParamsBtn.disabled = true;
    saveParamsBtn.innerHTML = '<span class="loading-spinner"></span> 保存中...';

    try {
        const response = await fetch(`${API_BASE_URL}/agent_param/change_agent_param`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const result = await response.json();
        if (response.ok) {
            showToast('参数保存成功', 'success');
            await reinitAgent();
        } else {
            showToast(`保存失败: ${result.detail || '未知错误'}`, 'error');
        }
    } catch (error) {
        console.error('保存参数失败:', error);
        showToast('网络错误，保存失败', 'error');
    } finally {
        saveParamsBtn.disabled = false;
        saveParamsBtn.innerHTML = '保存参数';
    }
}

// ========== 集合管理 ==========
let currentCollection = null;

// 加载当前集合名称
async function loadCurrentCollection() {
    try {
        const response = await fetch(`${API_BASE_URL}/collection_now`);
        if (response.ok) {
            currentCollection = await response.text(); // 返回纯文本
            currentCollectionDisplay.textContent = currentCollection;
        } else {
            currentCollectionDisplay.textContent = '加载失败';
            showToast('获取当前集合失败', 'error');
        }
    } catch (error) {
        console.error('加载当前集合失败:', error);
        currentCollectionDisplay.textContent = '加载失败';
        showToast('网络错误，获取当前集合失败', 'error');
    }
}

// 加载所有集合列表并渲染下拉菜单
async function loadCollectionList() {
    collectionList.innerHTML = '<div class="collection-item loading">加载中...</div>';
    try {
        const response = await fetch(`${API_BASE_URL}/collection_list`);
        if (response.ok) {
            const collections = await response.json(); // 预期 [{collection_name, vector_num}]
            if (collections.length === 0) {
                collectionList.innerHTML = '<div class="collection-item loading">暂无集合</div>';
                return;
            }
            collectionList.innerHTML = '';
            collections.forEach(item => {
                const div = document.createElement('div');
                div.className = 'collection-item';
                div.dataset.name = item.collection_name;
                div.innerHTML = `
                    <span>${item.collection_name}</span>
                    <span class="vector-count">(${item.vector_num})</span>
                `;
                div.addEventListener('click', () => selectCollection(item.collection_name));
                collectionList.appendChild(div);
            });
        } else {
            collectionList.innerHTML = '<div class="collection-item loading">加载失败，请重试</div>';
            showToast('获取集合列表失败', 'error');
        }
    } catch (error) {
        console.error('加载集合列表失败:', error);
        collectionList.innerHTML = '<div class="collection-item loading">网络错误</div>';
        showToast('网络错误，获取集合列表失败', 'error');
    }
}

// 切换下拉菜单显示/隐藏
function toggleCollectionDropdown() {
    if (collectionDropdown.classList.contains('hidden')) {
        // 展开前重新加载列表
        loadCollectionList();
        collectionDropdown.classList.remove('hidden');
    } else {
        hideCollectionDropdown();
    }
}

function hideCollectionDropdown() {
    collectionDropdown.classList.add('hidden');
}

// 选择新集合
async function selectCollection(collectionName) {
    if (collectionName === currentCollection) {
        hideCollectionDropdown();
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/collection_now/${encodeURIComponent(collectionName)}`, {
            method: 'POST'
        });
        const result = await response.text(); // 后端返回纯文本
        if (response.ok) {
            // 检查是否包含成功关键词（根据后端可能返回的字符串）
            if (result.includes('成功')) {
                showToast(`已切换至 ${collectionName}`, 'success');
                currentCollection = collectionName;
                currentCollectionDisplay.textContent = collectionName;
                hideCollectionDropdown();
                // 集合更改后需要重新加载知识库工具，建议调用 reinitAgent
                await reinitAgent();
            } else {
                showToast(`切换失败: ${result}`, 'error');
            }
        } else {
            showToast(`切换失败: ${result}`, 'error');
        }
    } catch (error) {
        console.error('切换集合失败:', error);
        showToast('网络错误，切换失败', 'error');
    }
}

// ========== 知识库工具提示词 ==========
let isSavingKnowledgePrompt = false;

// 加载知识库工具提示词
async function loadKnowledgePrompt() {
    knowledgePromptText.value = '加载中...';
    try {
        const response = await fetch(`${API_BASE_URL}/knowledge_prompt`);
        if (response.ok) {
            const text = await response.json(); // 后端返回纯文本
            knowledgePromptText.value = text;
        } else {
            knowledgePromptText.value = '加载失败，请重试';
            showToast('获取知识库提示词失败', 'error');
        }
    } catch (error) {
        console.error('加载知识库提示词失败:', error);
        knowledgePromptText.value = '网络错误，加载失败';
        showToast('网络错误，获取知识库提示词失败', 'error');
    }
}

// 保存知识库工具提示词
async function saveKnowledgePrompt() {
    if (isSavingKnowledgePrompt) return;
    const newPrompt = knowledgePromptText.value.trim();
    if (!newPrompt) {
        showToast('提示词不能为空', 'error');
        return;
    }

    isSavingKnowledgePrompt = true;
    saveKnowledgePromptBtn.disabled = true;
    saveKnowledgePromptBtn.innerHTML = '<span class="loading-spinner"></span> 保存中...';

    try {
        const response = await fetch(`${API_BASE_URL}/knowledge_prompt/${encodeURIComponent(newPrompt)}`, {
            method: 'POST'
        });
        const result = await response.text();
        if (response.ok) {
            // 检查结果是否包含成功信息
            if (result.includes('成功')) {
                showToast('知识库提示词保存成功', 'success');
                await reinitAgent(); // 重新初始化 agent 使新提示词生效
            } else {
                showToast(`保存失败: ${result}`, 'error');
            }
        } else {
            showToast(`保存失败: ${result}`, 'error');
        }
    } catch (error) {
        console.error('保存知识库提示词失败:', error);
        showToast('网络错误，保存失败', 'error');
    } finally {
        isSavingKnowledgePrompt = false;
        saveKnowledgePromptBtn.disabled = false;
        saveKnowledgePromptBtn.innerHTML = '保存知识库提示词';
    }
}

// 全局变量
let models = [];
let selectedModel = null;
let predictionCount = 0;

// DOM元素
const dropZone = document.getElementById('dropZone');
const modelFile = document.getElementById('modelFile');
const uploadBtn = document.getElementById('uploadBtn');
const uploadStatus = document.getElementById('uploadStatus');
const refreshModels = document.getElementById('refreshModels');
const searchModels = document.getElementById('searchModels');
const modelsList = document.getElementById('modelsList');
const modelInfo = document.getElementById('modelInfo');
const predictionArea = document.getElementById('predictionArea');
const totalModels = document.getElementById('totalModels');
const totalPredictions = document.getElementById('totalPredictions');
const activeModels = document.getElementById('activeModels');
const modal = document.getElementById('modal');
const closeModal = document.getElementById('closeModal');
const modalTitle = document.getElementById('modalTitle');
const modalContent = document.getElementById('modalContent');

// API基础URL
const API_BASE = '/api';

// 事件监听器
uploadBtn.addEventListener('click', () => modelFile.click());
modelFile.addEventListener('change', handleFileSelect);
dropZone.addEventListener('dragover', handleDragOver);
dropZone.addEventListener('drop', handleDrop);
refreshModels.addEventListener('click', loadModels);
searchModels.addEventListener('input', filterModels);
closeModal.addEventListener('click', () => modal.classList.add('hidden'));

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    loadModels();
    updateStats();
});

// 处理文件选择
function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        uploadModel(file);
    }
}

// 处理拖拽事件
function handleDragOver(event) {
    event.preventDefault();
    event.stopPropagation();
    dropZone.classList.add('bg-indigo-50');
}

function handleDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    dropZone.classList.remove('bg-indigo-50');
    
    const files = event.dataTransfer.files;
    if (files.length) {
        uploadModel(files[0]);
    }
}

// 上传模型
async function uploadModel(file) {
    const formData = new FormData();
    formData.append('model', file);
    
    showStatus('正在上传模型...', 'info');
    
    try {
        const response = await fetch(`${API_BASE}/models`, {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showStatus(`模型部署成功: ${result.model_name}`, 'success');
            loadModels();
        } else {
            showStatus(`上传失败: ${result.error}`, 'error');
        }
    } catch (error) {
        showStatus(`上传失败: ${error.message}`, 'error');
    }
}

// 显示上传状态
function showStatus(message, type) {
    uploadStatus.textContent = message;
    uploadStatus.className = 'p-4 rounded-lg ';
    
    switch (type) {
        case 'success':
            uploadStatus.classList.add('bg-green-100', 'text-green-800');
            break;
        case 'error':
            uploadStatus.classList.add('bg-red-100', 'text-red-800');
            break;
        case 'info':
            uploadStatus.classList.add('bg-blue-100', 'text-blue-800');
            break;
        default:
            uploadStatus.classList.add('bg-gray-100', 'text-gray-800');
    }
    
    uploadStatus.classList.remove('hidden');
    
    // 3秒后隐藏状态消息
    setTimeout(() => {
        uploadStatus.classList.add('hidden');
    }, 3000);
}

// 加载模型列表
async function loadModels() {
    try {
        const response = await fetch(`${API_BASE}/models`);
        models = await response.json();
        
        if (response.ok) {
            displayModels(models);
            updateStats();
        }